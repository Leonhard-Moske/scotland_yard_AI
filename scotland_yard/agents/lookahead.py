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
    entropy,
    normalized,
    predictive_step,
)
from ..board import DETECTIVE_TRANSPORTS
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
