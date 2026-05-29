"""Game rules: legal-move generation, applying moves, turn flow, and win/lose detection.

The core is functional: ``apply_move(state, move)`` returns a *new* state (the input is not
mutated), which suits search and self-play. Turn order per round is Mr. X, then each detective once.
A detective with no legal move is skipped automatically; if no detective can move at all, Mr. X wins.
"""

from __future__ import annotations

from .board import Transport
from .state import MAX_MOVES, REVEAL_MOVES, DoubleMove, GameState, Move
from .tickets import TRANSPORT_TICKET, Ticket


# -- legal moves --------------------------------------------------------------


def legal_moves(state: GameState) -> list[Move | DoubleMove]:
    """Legal moves for whoever is to move. Empty if the game is over."""
    if state.is_terminal:
        return []
    if state.mr_x_to_move:
        return _mr_x_moves(state)
    return list(_detective_moves(state, state.current_player - 1))


def _mr_x_single_moves(state: GameState) -> list[Move]:
    pos = state.mr_x_pos
    blocked = set(state.detective_pos)  # Mr. X may not step onto a detective
    seen: set[tuple[Ticket, int]] = set()
    moves: list[Move] = []
    for transport, dest in state.board.moves_from(pos):
        if dest in blocked:
            continue
        # A matching specific ticket (taxi/bus/underground); WATER has no specific ticket.
        if transport is not Transport.WATER:
            specific = TRANSPORT_TICKET[transport]
            key = (specific, dest)
            if state.mr_x_wallet.has(specific) and key not in seen:
                seen.add(key)
                moves.append(Move(specific, dest))
        # A black ticket works on any edge (incl. ferry) and hides the mode.
        if state.mr_x_wallet.has(Ticket.BLACK) and (Ticket.BLACK, dest) not in seen:
            seen.add((Ticket.BLACK, dest))
            moves.append(Move(Ticket.BLACK, dest))
    return moves


def _mr_x_moves(state: GameState) -> list[Move | DoubleMove]:
    singles = _mr_x_single_moves(state)
    moves: list[Move | DoubleMove] = list(singles)
    if state.double_moves > 0 and state.mr_x_move_count + 2 <= MAX_MOVES:
        for first in singles:
            after = state.clone()
            _mr_x_leg(after, first)
            for second in _mr_x_single_moves(after):
                moves.append(DoubleMove(first, second))
    return moves


def _detective_moves(state: GameState, i: int) -> list[Move]:
    pos = state.detective_pos[i]
    others = {p for j, p in enumerate(state.detective_pos) if j != i}
    seen: set[tuple[Ticket, int]] = set()
    moves: list[Move] = []
    for transport, dest in state.board.moves_from(pos):
        if transport is Transport.WATER:  # detectives can't use ferries
            continue
        if dest in others:  # may step onto Mr. X (capture), but not onto another detective
            continue
        ticket = TRANSPORT_TICKET[transport]
        key = (ticket, dest)
        if state.detective_wallets[i].has(ticket) and key not in seen:
            seen.add(key)
            moves.append(Move(ticket, dest))
    return moves


# -- applying moves -----------------------------------------------------------


def apply_move(state: GameState, move: Move | DoubleMove) -> GameState:
    """Apply ``move`` for the current player and return the resulting new state."""
    if state.is_terminal:
        raise ValueError("game is over")
    s = state.clone()
    if s.mr_x_to_move:
        _do_mr_x(s, move)
    else:
        if not isinstance(move, Move):
            raise ValueError("detectives cannot play a double move")
        _do_detective(s, move)
    _advance(s)
    return s


def _do_mr_x(s: GameState, move: Move | DoubleMove) -> None:
    if isinstance(move, DoubleMove):
        if s.double_moves <= 0:
            raise ValueError("no double-move card available")
        s.double_moves -= 1
        _mr_x_leg(s, move.first)
        _mr_x_leg(s, move.second)
    else:
        _mr_x_leg(s, move)


def _mr_x_leg(s: GameState, move: Move) -> None:
    s.mr_x_wallet = s.mr_x_wallet.spend(move.ticket)  # Mr. X's spent tickets leave the game
    s.mr_x_pos = move.dest
    s.mr_x_move_count += 1
    s.travel_log.append((move.ticket, move.dest))
    if s.mr_x_move_count in REVEAL_MOVES:
        s.revealed[s.mr_x_move_count] = move.dest
        s.last_revealed = move.dest


def _do_detective(s: GameState, move: Move) -> None:
    i = s.current_player - 1
    s.detective_wallets[i] = s.detective_wallets[i].spend(move.ticket)
    s.mr_x_wallet = s.mr_x_wallet.add(move.ticket)  # used detective ticket goes to Mr. X
    s.detective_pos[i] = move.dest
    if move.dest == s.mr_x_pos:
        s.winner = "detectives"


# -- turn flow ----------------------------------------------------------------


def _advance(s: GameState) -> None:
    if s.is_terminal:
        return
    if s.current_player == 0:
        nxt = _next_movable_detective(s, 1)
        if nxt is None:  # no detective can move -> Mr. X escapes
            s.winner = "mr_x"
        else:
            s.current_player = nxt
    else:
        nxt = _next_movable_detective(s, s.current_player + 1)
        if nxt is None:
            _begin_mr_x_turn(s)
        else:
            s.current_player = nxt


def _next_movable_detective(s: GameState, start: int) -> int | None:
    """First detective player-index in ``start..n`` that has a legal move, else None."""
    for player in range(start, s.num_detectives + 1):
        if _detective_moves(s, player - 1):
            return player
    return None


def _begin_mr_x_turn(s: GameState) -> None:
    s.current_player = 0
    if s.mr_x_move_count >= MAX_MOVES:  # survived all 24 moves
        s.winner = "mr_x"
    elif not _mr_x_single_moves(s):  # cornered with nowhere to go
        s.winner = "detectives"
