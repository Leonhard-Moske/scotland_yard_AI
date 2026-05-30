"""Role-masked views of the game state.

Mr. X sees everything. Detectives see their own positions/wallets, the transport modes Mr. X used
each move (always public, including "black" when he hides), and Mr. X's position only on reveal
boxes (3/8/13/18/24) — captured here as the last revealed position and at which move it happened.
"""

from __future__ import annotations

from dataclasses import dataclass

from .state import GameState
from .tickets import Ticket, Wallet


@dataclass(frozen=True)
class Observation:
    role: str  # "mr_x" | "detective"
    current_player: int
    mr_x_move_count: int
    detective_positions: tuple[int, ...]
    detective_wallets: tuple[Wallet, ...]
    # Public history of the transport mode Mr. X used on each move (black shown as black).
    mr_x_ticket_history: tuple[Ticket, ...]
    last_revealed_position: int | None
    last_revealed_move: int | None
    winner: str | None
    # Detective-side public knowledge: the set of stations Mr. X could currently be on. Supplied by
    # the driver (which maintains the BeliefTracker), since a detective agent can't watch Mr. X move.
    mr_x_belief: frozenset[int] | None = None
    # The 'analog' belief: a probability distribution over Mr. X's location (for lookahead agents).
    # Given to both roles — it is public info Mr. X can also reconstruct.
    mr_x_belief_dist: dict[int, float] | None = None
    # Only populated for the Mr. X view.
    mr_x_position: int | None = None
    mr_x_wallet: Wallet | None = None
    double_moves: int | None = None


def _last_revealed_move(state: GameState) -> int | None:
    return max(state.revealed) if state.revealed else None


def observe(state: GameState, role: str, belief=None, belief_dist=None) -> Observation:
    """Build the observation for ``role`` ("mr_x" or "detective").

    ``belief`` (possible Mr. X stations) is attached to the detective view; ``belief_dist`` (the
    probability distribution) is attached to both views. The driver supplies them from the trackers
    it maintains.
    """
    dist = dict(belief_dist) if belief_dist is not None else None
    common = dict(
        current_player=state.current_player,
        mr_x_move_count=state.mr_x_move_count,
        detective_positions=tuple(state.detective_pos),
        detective_wallets=tuple(w.clone() for w in state.detective_wallets),
        mr_x_ticket_history=tuple(ticket for ticket, _pos in state.travel_log),
        last_revealed_position=state.last_revealed,
        last_revealed_move=_last_revealed_move(state),
        winner=state.winner,
    )
    if role == "mr_x":
        return Observation(
            role="mr_x",
            mr_x_position=state.mr_x_pos,
            mr_x_wallet=state.mr_x_wallet.clone(),
            double_moves=state.double_moves,
            mr_x_belief_dist=dist,
            **common,
        )
    if role == "detective":
        return Observation(
            role="detective",
            mr_x_belief=frozenset(belief) if belief is not None else None,
            mr_x_belief_dist=dist,
            **common,
        )
    raise ValueError(f"unknown role: {role!r}")
