"""Game state and move types.

Players are indexed by ``current_player``: ``0`` is Mr. X, ``1..n`` are detectives (detective
``i`` has list index ``i-1``). The state carries Mr. X's *true* position; hiding it from detectives
is the job of ``observation.py``, not the state itself.
"""

from __future__ import annotations

from dataclasses import dataclass

from .board import Board
from .tickets import DETECTIVE_START, MR_X_DOUBLE_MOVES, Ticket, Wallet, mr_x_start

MAX_MOVES = 24
REVEAL_MOVES = frozenset({3, 8, 13, 18, 24})


@dataclass(frozen=True)
class Move:
    """A single leg: spend ``ticket`` to step to ``dest``."""

    ticket: Ticket
    dest: int

    def __repr__(self) -> str:
        return f"{self.ticket.value}->{self.dest}"


@dataclass(frozen=True)
class DoubleMove:
    """Mr. X's two-leg turn, consuming a double-move card and two travel-log boxes."""

    first: Move
    second: Move

    def __repr__(self) -> str:
        return f"double[{self.first}, {self.second}]"


class GameState:
    def __init__(
        self,
        board: Board,
        num_detectives: int,
        mr_x_pos: int,
        mr_x_wallet: Wallet,
        double_moves: int,
        detective_pos: list[int],
        detective_wallets: list[Wallet],
        mr_x_move_count: int = 0,
        current_player: int = 0,
        travel_log: list[tuple[Ticket, int]] | None = None,
        revealed: dict[int, int] | None = None,
        last_revealed: int | None = None,
        winner: str | None = None,
    ):
        self.board = board
        self.num_detectives = num_detectives
        self.mr_x_pos = mr_x_pos
        self.mr_x_wallet = mr_x_wallet
        self.double_moves = double_moves
        self.detective_pos = detective_pos
        self.detective_wallets = detective_wallets
        self.mr_x_move_count = mr_x_move_count
        self.current_player = current_player
        # Mr. X's travel log: (ticket used, true position) per filled box. Visibility is applied
        # downstream — detectives only learn the position on reveal boxes.
        self.travel_log = travel_log if travel_log is not None else []
        self.revealed = revealed if revealed is not None else {}
        self.last_revealed = last_revealed
        self.winner = winner  # None | "mr_x" | "detectives"

    @property
    def mr_x_to_move(self) -> bool:
        return self.current_player == 0

    @property
    def is_terminal(self) -> bool:
        return self.winner is not None

    def clone(self) -> "GameState":
        return GameState(
            board=self.board,
            num_detectives=self.num_detectives,
            mr_x_pos=self.mr_x_pos,
            mr_x_wallet=self.mr_x_wallet.clone(),
            double_moves=self.double_moves,
            detective_pos=list(self.detective_pos),
            detective_wallets=[w.clone() for w in self.detective_wallets],
            mr_x_move_count=self.mr_x_move_count,
            current_player=self.current_player,
            travel_log=list(self.travel_log),
            revealed=dict(self.revealed),
            last_revealed=self.last_revealed,
            winner=self.winner,
        )


def new_game(
    board: Board,
    mr_x_start_pos: int,
    detective_start_pos: list[int],
) -> GameState:
    """Create a fresh game. Mr. X moves first (``current_player == 0``)."""
    num = len(detective_start_pos)
    return GameState(
        board=board,
        num_detectives=num,
        mr_x_pos=mr_x_start_pos,
        mr_x_wallet=Wallet(mr_x_start(num)),
        double_moves=MR_X_DOUBLE_MOVES,
        detective_pos=list(detective_start_pos),
        detective_wallets=[Wallet(DETECTIVE_START) for _ in range(num)],
    )
