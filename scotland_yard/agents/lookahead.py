"""Lookahead search agents (Phase 3, Part 2).

``LookaheadDetective`` (D2): the detectives are optimised as a **single entity over the joint move
space**. On a detective's turn it chooses the best *combination* of moves for all detectives that
haven't moved yet this round (holding the already-moved ones fixed), scoring each combination by a
depth-limited *expected-capture-time* search over the probabilistic belief:

    V = (1 - c) * (1 + V_next)         c = belief mass the detectives cover this round

At the horizon the leaf estimates remaining time by expected coverage distance (default) or belief
perplexity (entropy). No belief partition is used — division of labour emerges from the joint
objective (covering distinct mass beats piling onto the same mass). Candidate moves per detective are
pruned to the top-K by coverage to bound the joint branching.

``X2`` (Mr. X lookahead) is added in the next step.
"""

from __future__ import annotations

from itertools import product

from ..belief import (
    DEFAULT_ALPHA,
    DEFAULT_TEMPERATURE,
    WeightedBelief,
    entropy,
    normalized,
    predictive_step,
)
from ..board import DETECTIVE_TRANSPORTS
from ..state import REVEAL_MOVES, DoubleMove, Move
from ..tickets import TRANSPORT_TICKET, Ticket
from .base import Agent

_TICKET_PRIORITY = {Ticket.TAXI: 0, Ticket.BUS: 1, Ticket.UNDERGROUND: 2, Ticket.BLACK: 3}


class LookaheadDetective(Agent):
    def __init__(self, depth: int = 1, leaf: str = "coverage", top_k: int = 4,
                 alpha: float = DEFAULT_ALPHA, temperature: float = DEFAULT_TEMPERATURE):
        self.depth = depth
        self.leaf = leaf  # "coverage" | "entropy"
        self.k = top_k
        self.alpha = alpha
        self.temperature = temperature

    def reset(self, role, board, observation):
        super().reset(role, board, observation)
        self.board = board

    def choose(self, observation, legal_moves):
        dist = observation.mr_x_belief_dist or {}
        positions = list(observation.detective_positions)
        wallets = observation.detective_wallets
        n = len(positions)
        me = observation.current_player - 1
        if not dist:
            return min(legal_moves, key=lambda m: m.dest)

        # Plan jointly over the detectives that haven't moved yet (me and higher); hold the rest.
        fixed = {positions[j] for j in range(me)}
        movers = list(range(me, n))
        candidates = {me: self._rank_dests({m.dest for m in legal_moves}, dist)}
        for j in movers:
            if j != me:
                candidates[j] = self._legal_dests(positions[j], wallets[j], fixed, dist)

        best_combo, best_val = None, float("inf")
        for combo in product(*(candidates[j] for j in movers)):
            if len(set(combo)) < len(combo):
                continue  # two detectives can't end on the same station
            new_positions = list(positions)
            for j, dest in zip(movers, combo):
                new_positions[j] = dest
            val = self._round_value(dist, new_positions, self.depth)
            if val < best_val:
                best_val, best_combo = val, combo

        me_dest = best_combo[0]  # `me` is the first mover
        options = [m for m in legal_moves if m.dest == me_dest]
        return min(options, key=lambda m: (_TICKET_PRIORITY[m.ticket], m.dest))

    # -- search ---------------------------------------------------------------

    def _round_value(self, dist, positions, d):
        """Expected rounds to capture, given the detectives just moved to ``positions``."""
        occupied = set(positions)
        captured = sum(p for s, p in dist.items() if s in occupied)
        remaining = normalized({s: p for s, p in dist.items() if s not in occupied})
        if d <= 1 or captured >= 1.0 - 1e-9 or not remaining:
            return (1 - captured) * (1 + self._leaf(remaining, positions))

        propagated = predictive_step(self.board, remaining, positions, self.alpha, self.temperature)
        # Next round: all detectives move jointly again (tickets ignored in the rollout).
        cands = [self._legal_dests(pos, None, set(), propagated) for pos in positions]
        best_future = float("inf")
        for combo in product(*cands):
            if len(set(combo)) < len(combo):
                continue
            best_future = min(best_future, self._round_value(propagated, list(combo), d - 1))
        if best_future == float("inf"):
            best_future = self._leaf(propagated, positions)
        return (1 - captured) * (1 + best_future)

    # -- helpers --------------------------------------------------------------

    def _coverage(self, node, dist):
        return sum(p * self.board.distance(node, s) for s, p in dist.items())

    def _rank_dests(self, dests, dist):
        return sorted(dests, key=lambda d: self._coverage(d, dist))[: self.k]

    def _legal_dests(self, pos, wallet, blocked, dist):
        dests = set()
        for t in DETECTIVE_TRANSPORTS:
            if wallet is None or wallet[TRANSPORT_TICKET[t]] > 0:
                dests |= self.board.neighbors(pos, t)
        dests -= blocked
        if not dests:
            return [pos]  # stuck: stay put so the joint product still forms
        return self._rank_dests(dests, dist)

    def _leaf(self, dist, positions):
        if not dist:
            return 0.0
        if self.leaf == "entropy":
            return 2 ** entropy(dist)  # effective number of locations (perplexity)
        return sum(p * min(self.board.distance(s, det) for det in positions)
                   for s, p in dist.items())


class LookaheadMrX(Agent):
    """X2: Mr. X searches over his own moves to maximize survival + unpredictability.

    He reconstructs the detectives' belief (public info) and simulates their response per a model:
    ``adversarial`` (worst case — they head for his true position; default) or ``belief`` (each
    detective heads for the nearest likely station, no partition). The leaf rewards distance to the
    nearest detective plus belief entropy (staying hard to pin down). Black/double tickets follow the
    X1 emergency policy on top of the search.

    Note: the ``belief`` model is a poor predictor of the real heuristic detectives and makes Mr. X a
    *worse* evader than the simple X1 — a "good search, wrong opponent model" failure. The robust
    ``adversarial`` (worst-case) model, with depth ≥ 2, beats X1. Both are kept for comparison.
    """

    def __init__(self, depth: int = 2, detective_model: str = "adversarial", entropy_weight: float = 1.0,
                 alpha: float = DEFAULT_ALPHA, temperature: float = DEFAULT_TEMPERATURE):
        self.depth = depth
        self.detective_model = detective_model  # "belief" | "adversarial"
        self.entropy_weight = entropy_weight
        self.alpha = alpha
        self.temperature = temperature

    def reset(self, role, board, observation):
        super().reset(role, board, observation)
        self.board = board

    def choose(self, observation, legal_moves):
        pos = observation.mr_x_position
        dets = tuple(observation.detective_positions)
        dist = observation.mr_x_belief_dist or {pos: 1.0}
        move_count = observation.mr_x_move_count
        singles = [m for m in legal_moves if isinstance(m, Move)]
        plain = [m for m in singles if m.ticket is not Ticket.BLACK]
        doubles = [m for m in legal_moves if isinstance(m, DoubleMove)]

        # Search each plain move; pick the best by (survival+unpredictability, mobility).
        scored = {m: self._after_move(pos, dets, dist, move_count, m.ticket, m.dest, self.depth - 1)
                  for m in plain}
        best_plain = max(plain, key=lambda m: (scored[m], self._mobility(m.dest, dets), -m.dest),
                         default=None)
        current = self._nearest(pos, dets)
        can_improve = any(self._nearest(m.dest, dets) > current for m in plain)

        # Emergency specials (X1 policy) layered on top of the search's destination choice.
        # Double only when truly cornered: a detective adjacent and no single move buys distance.
        if current <= 1 and not can_improve and doubles and (observation.double_moves or 0) > 0:
            return max(doubles, key=lambda dm: (self._nearest(dm.second.dest, dets),
                                                self._mobility(dm.second.dest, dets), -dm.second.dest))
        if best_plain is None:
            return singles[0]
        if current <= 2:
            black_to_best = next((m for m in singles
                                  if m.ticket is Ticket.BLACK and m.dest == best_plain.dest), None)
            if black_to_best is not None:
                return black_to_best  # hide the mode while fleeing
        return best_plain

    # -- search ---------------------------------------------------------------

    def _after_move(self, pos, dets, dist, move_count, ticket, dest, d):
        """Value of Mr. X playing (ticket, dest): update belief, let detectives respond, recurse."""
        belief = WeightedBelief.from_dist(self.board, dist, self.alpha, self.temperature)
        reveal = dest if (move_count + 1) in REVEAL_MOVES else None
        belief.mr_x_moved(ticket, dets, reveal)
        new_dets = self._detectives_respond(belief.dist, dets, dest)
        belief.detectives_moved(new_dets)
        if dest in new_dets:
            return float("-inf")  # caught
        return self._value(dest, new_dets, belief.dist, move_count + 1, d)

    def _value(self, pos, dets, dist, move_count, d):
        if d <= 0:
            return self._leaf(pos, dets, dist)
        best = max((self._after_move(pos, dets, dist, move_count, ticket, dest, d - 1)
                    for ticket, dest in self._his_moves(pos, dets)), default=float("-inf"))
        return best if best > float("-inf") else self._leaf(pos, dets, dist)

    def _leaf(self, pos, dets, dist):
        return self._nearest(pos, dets) + self.entropy_weight * entropy(dist)

    def _his_moves(self, pos, dets):
        """Plain (non-black) moves to neighbours not occupied by a detective; one ticket per dest."""
        by_dest = {}
        for mode in DETECTIVE_TRANSPORTS:
            for nbr in self.board.neighbors(pos, mode):
                if nbr not in dets and nbr not in by_dest:
                    by_dest[nbr] = TRANSPORT_TICKET[mode]
        return [(ticket, dest) for dest, ticket in by_dest.items()]

    def _detectives_respond(self, belief_dist, dets, mr_x_pos):
        support = list(belief_dist) or [mr_x_pos]
        moved = []
        for d in dets:
            target = mr_x_pos if self.detective_model == "adversarial" else \
                min(support, key=lambda s: self.board.distance(d, s))
            options = {d}
            for t in DETECTIVE_TRANSPORTS:
                options |= self.board.neighbors(d, t)
            moved.append(min(options, key=lambda n: self.board.distance(n, target)))
        return tuple(moved)

    def _nearest(self, node, dets):
        return min(self.board.distance(node, d) for d in dets)

    def _mobility(self, node, dets):
        return len(self.board.black_neighbors(node) - set(dets))
