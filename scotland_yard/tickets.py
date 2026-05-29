"""Tickets and ticket wallets.

A ticket is spent to traverse an edge. Taxi/bus/underground tickets match the edge type; a BLACK
ticket is a wildcard that traverses any edge (including ferry/`water`) and hides the mode. The
DOUBLE-move card is tracked separately on the state (it is not a per-edge ticket).

Ticket economy: when a *detective* spends a ticket it is handed to Mr. X (his wallet grows). When
*Mr. X* spends a ticket it leaves the game (his supply is finite). This is why Mr. X effectively
never runs out while detectives can.
"""

from __future__ import annotations

from enum import Enum

from .board import Transport


class Ticket(str, Enum):
    TAXI = "taxi"
    BUS = "bus"
    UNDERGROUND = "underground"
    BLACK = "black"


# The specific ticket an edge of each transport type requires. WATER has no specific ticket — it is
# reachable only with a BLACK ticket.
TRANSPORT_TICKET: dict[Transport, Ticket] = {
    Transport.TAXI: Ticket.TAXI,
    Transport.BUS: Ticket.BUS,
    Transport.UNDERGROUND: Ticket.UNDERGROUND,
    Transport.WATER: Ticket.BLACK,
}

DETECTIVE_START: dict[Ticket, int] = {Ticket.TAXI: 11, Ticket.BUS: 8, Ticket.UNDERGROUND: 4}
MR_X_DOUBLE_MOVES = 2


def mr_x_start(num_detectives: int) -> dict[Ticket, int]:
    """Mr. X's opening wallet: 4 taxi, 3 bus, 3 underground, and one black per detective."""
    return {
        Ticket.TAXI: 4,
        Ticket.BUS: 3,
        Ticket.UNDERGROUND: 3,
        Ticket.BLACK: num_detectives,
    }


class Wallet:
    """An immutable-by-convention bag of ticket counts. ``spend``/``add`` return new wallets."""

    __slots__ = ("counts",)

    def __init__(self, counts: dict[Ticket, int]):
        self.counts: dict[Ticket, int] = {t: counts.get(t, 0) for t in Ticket}

    def has(self, ticket: Ticket) -> bool:
        return self.counts[ticket] > 0

    def spend(self, ticket: Ticket) -> "Wallet":
        if not self.has(ticket):
            raise ValueError(f"no {ticket.value} ticket to spend")
        new = dict(self.counts)
        new[ticket] -= 1
        return Wallet(new)

    def add(self, ticket: Ticket) -> "Wallet":
        new = dict(self.counts)
        new[ticket] += 1
        return Wallet(new)

    def total(self) -> int:
        return sum(self.counts.values())

    def clone(self) -> "Wallet":
        return Wallet(self.counts)

    def __getitem__(self, ticket: Ticket) -> int:
        return self.counts[ticket]

    def __repr__(self) -> str:
        body = " ".join(f"{t.value}={self.counts[t]}" for t in Ticket if self.counts[t])
        return f"Wallet({body or 'empty'})"
