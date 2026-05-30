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

from .board import Transport
from .tickets import Ticket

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


def update_from_transition(tracker: BeliefTracker, before, after) -> None:
    """Fold the public consequences of one applied move into ``tracker``.

    Shared by the runner, CLI, and renderer so the belief bookkeeping lives in one place.
    """
    if before.mr_x_to_move:
        for idx in range(len(before.travel_log), len(after.travel_log)):
            ticket, _pos = after.travel_log[idx]
            tracker.mr_x_moved(ticket, before.detective_pos, after.revealed.get(idx + 1))
    else:
        tracker.detectives_moved(after.detective_pos)
