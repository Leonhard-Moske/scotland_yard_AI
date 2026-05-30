"""Belief-state tracker — the detectives' model of where Mr. X could be.

This is the reusable backbone for every smart agent. From the detectives' viewpoint Mr. X's exact
square is unknown; what *is* public is (a) the transport mode he used each move, (b) his position on
reveal moves, and (c) that he is never on a detective's square (or he'd be caught). The tracker
maintains the set of stations consistent with all of that.

It is a plain reachable-set tracker (every consistent station is equally "possible"). A weighted
probability distribution is a natural later upgrade; the set is exact and sufficient to start.

Invariant (tested): Mr. X's true position is always inside ``possible``.
"""

from __future__ import annotations

import math
from collections import defaultdict

from .board import Transport
from .tickets import Ticket

# Default Mr. X transition model: q = alpha * uniform + (1-alpha) * softmax(distance / temperature)
# over consistent moves. alpha=1 -> belief-flood; alpha=0 -> pure flight-weighted.
DEFAULT_ALPHA = 0.5
DEFAULT_TEMPERATURE = 2.0

# Which board transports a revealed ticket could have used.
_TICKET_MODES: dict[Ticket, tuple[Transport, ...]] = {
    Ticket.TAXI: (Transport.TAXI,),
    Ticket.BUS: (Transport.BUS,),
    Ticket.UNDERGROUND: (Transport.UNDERGROUND,),
    # A black ticket hides the mode and could even be a ferry, so any edge is possible.
    Ticket.BLACK: (Transport.TAXI, Transport.BUS, Transport.UNDERGROUND, Transport.WATER),
}


class BeliefTracker:
    def __init__(self, board, detective_positions):
        self.board = board
        # Initially Mr. X is anywhere except on a detective.
        self.possible: set[int] = set(board.stations) - set(detective_positions)

    def mr_x_moved(self, ticket: Ticket, detective_positions, revealed: int | None = None) -> None:
        """Update for one Mr. X leg, given the public ticket and optional revealed position."""
        if revealed is not None:
            self.possible = {revealed}
            return
        modes = _TICKET_MODES[ticket]
        nxt: set[int] = set()
        for p in self.possible:
            for mode in modes:
                nxt |= self.board.neighbors(p, mode)
        # He cannot have stepped onto a detective.
        self.possible = nxt - set(detective_positions)

    def detectives_moved(self, detective_positions) -> None:
        """After detectives move, Mr. X is not on any square they now occupy."""
        self.possible -= set(detective_positions)

    def __len__(self) -> int:
        return len(self.possible)


def _blend_weights(board, dests, detective_positions, alpha, temperature) -> dict[int, float]:
    """q over ``dests``: a blend of uniform and a flight-weighted softmax (farther = more likely)."""
    dests = list(dests)
    uniform = 1.0 / len(dests)
    if detective_positions:
        far = [min(board.distance(d, det) for det in detective_positions) for d in dests]
    else:
        far = [0.0] * len(dests)
    exps = [math.exp(d / temperature) for d in far]
    z = sum(exps)
    return {d: alpha * uniform + (1 - alpha) * (e / z) for d, e in zip(dests, exps)}


def _normalize(dist: dict[int, float]) -> None:
    total = sum(dist.values())
    if total > 0:
        for k in dist:
            dist[k] /= total


def normalized(dist: dict[int, float]) -> dict[int, float]:
    """Return a renormalized copy (or a plain copy if the mass is zero)."""
    total = sum(dist.values())
    return {k: v / total for k, v in dist.items()} if total > 0 else dict(dist)


def entropy(dist: dict[int, float]) -> float:
    """Shannon entropy in bits; 0 = pinned down, log2(N) = uniform over N stations."""
    return -sum(p * math.log2(p) for p in dist.values() if p > 0)


class WeightedBelief:
    """A probability distribution over Mr. X's location (the 'analog' belief).

    The support equals the set-based tracker's ``possible``; this adds probabilities via a tunable
    transition model. Used by the lookahead agents (D2/X2).
    """

    def __init__(self, board, detective_positions, alpha=DEFAULT_ALPHA, temperature=DEFAULT_TEMPERATURE):
        self.board = board
        self.alpha = alpha
        self.temperature = temperature
        stations = set(board.stations) - set(detective_positions)
        u = 1.0 / len(stations)
        self.dist: dict[int, float] = {s: u for s in stations}

    @classmethod
    def from_dist(cls, board, dist, alpha=DEFAULT_ALPHA, temperature=DEFAULT_TEMPERATURE):
        """Build a tracker around an existing distribution (used by lookahead simulations)."""
        obj = cls.__new__(cls)
        obj.board, obj.alpha, obj.temperature, obj.dist = board, alpha, temperature, dict(dist)
        return obj

    def mr_x_moved(self, ticket: Ticket, detective_positions, revealed: int | None = None) -> None:
        if revealed is not None:
            self.dist = {revealed: 1.0}
            return
        modes = _TICKET_MODES[ticket]
        new: dict[int, float] = defaultdict(float)
        blocked = set(detective_positions)
        for source, p_source in self.dist.items():
            dests = set()
            for mode in modes:
                dests |= self.board.neighbors(source, mode)
            dests -= blocked
            if not dests:
                continue
            for dest, q in _blend_weights(self.board, dests, detective_positions,
                                          self.alpha, self.temperature).items():
                new[dest] += p_source * q
        _normalize(new)
        self.dist = dict(new)

    def detectives_moved(self, detective_positions) -> None:
        for d in detective_positions:
            self.dist.pop(d, None)
        _normalize(self.dist)

    @property
    def support(self) -> set[int]:
        return set(self.dist)

    def entropy(self) -> float:
        return entropy(self.dist)

    def __len__(self) -> int:
        return len(self.dist)


def predictive_step(board, dist: dict[int, float], detective_positions,
                    alpha=DEFAULT_ALPHA, temperature=DEFAULT_TEMPERATURE) -> dict[int, float]:
    """Propagate a belief distribution one Mr. X move forward over *any* transport (for lookahead)."""
    new: dict[int, float] = defaultdict(float)
    blocked = set(detective_positions)
    for source, p_source in dist.items():
        dests = board.black_neighbors(source) - blocked
        if not dests:
            continue
        for dest, q in _blend_weights(board, dests, detective_positions, alpha, temperature).items():
            new[dest] += p_source * q
    _normalize(new)
    return dict(new)


def update_from_transition(tracker, before, after) -> None:
    """Fold the public consequences of one applied move into ``tracker``.

    Shared by the runner, CLI, and renderer so the belief bookkeeping lives in one place.
    """
    if before.mr_x_to_move:
        for idx in range(len(before.travel_log), len(after.travel_log)):
            ticket, _pos = after.travel_log[idx]
            tracker.mr_x_moved(ticket, before.detective_pos, after.revealed.get(idx + 1))
    else:
        tracker.detectives_moved(after.detective_pos)
