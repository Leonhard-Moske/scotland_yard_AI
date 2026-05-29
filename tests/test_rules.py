"""Engine rules: tickets, moves, reveals, double moves, captures, win/lose."""

import pytest

from scotland_yard.board import Transport, load_board
from scotland_yard.observation import observe
from scotland_yard.rules import apply_move, legal_moves
from scotland_yard.state import REVEAL_MOVES, DoubleMove, GameState, Move, new_game
from scotland_yard.tickets import DETECTIVE_START, Ticket, Wallet, mr_x_start


@pytest.fixture(scope="module")
def board():
    return load_board()


# -- helpers ------------------------------------------------------------------


def taxi_neighbors(board, s):
    return sorted(board.neighbors(s, Transport.TAXI))


def find_taxi_path(board):
    """Return (a, b, c) distinct stations connected a-b-c by taxi edges."""
    for a in sorted(board.stations):
        for b in taxi_neighbors(board, a):
            for c in taxi_neighbors(board, b):
                if c not in (a, b):
                    return a, b, c
    raise AssertionError("no taxi path found")


def find_min_degree_station(board):
    """Return (station, sorted neighbors) for the station with the fewest total neighbors."""
    s = min(board.stations, key=lambda x: len(board.black_neighbors(x)))
    return s, sorted(board.black_neighbors(s))


def find_mover(board, forbidden):
    """A detective start ``m`` with a taxi destination ``d``, both outside ``forbidden``."""
    for m in sorted(board.stations):
        if m in forbidden:
            continue
        for d in taxi_neighbors(board, m):
            if d not in forbidden:
                return m, d
    raise AssertionError("no mover found")


def make_state(board, mr_x_pos, det_pos, *, current_player=0, move_count=0,
               mr_x_wallet=None, det_wallets=None, double_moves=2):
    n = len(det_pos)
    return GameState(
        board=board,
        num_detectives=n,
        mr_x_pos=mr_x_pos,
        mr_x_wallet=mr_x_wallet or Wallet(mr_x_start(n)),
        double_moves=double_moves,
        detective_pos=list(det_pos),
        detective_wallets=det_wallets or [Wallet(DETECTIVE_START) for _ in range(n)],
        mr_x_move_count=move_count,
        current_player=current_player,
    )


# -- setup --------------------------------------------------------------------


def test_new_game_wallets(board):
    g = new_game(board, mr_x_start_pos=1, detective_start_pos=[10, 20, 30])
    assert g.mr_x_to_move
    assert g.double_moves == 2
    assert g.mr_x_wallet[Ticket.BLACK] == 3  # one per detective
    assert g.mr_x_wallet[Ticket.TAXI] == 4
    for w in g.detective_wallets:
        assert (w[Ticket.TAXI], w[Ticket.BUS], w[Ticket.UNDERGROUND]) == (11, 8, 4)


# -- move generation ----------------------------------------------------------


def test_detective_cannot_use_ferry_or_share_square(board):
    # Put two detectives adjacent and confirm neither generates a move onto the other.
    a, b, _c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=199, det_pos=[a, b], current_player=1)
    moves = legal_moves(s)
    assert all(m.dest != b for m in moves)  # cannot step onto the other detective
    assert all(m.ticket != Ticket.BLACK for m in moves)  # detectives have no black/ferry


def test_detective_move_blocked_without_ticket(board):
    a, b, _c = find_taxi_path(board)
    empty = Wallet({})
    s = make_state(board, mr_x_pos=199, det_pos=[a], current_player=1,
                   det_wallets=[empty])
    assert legal_moves(s) == []


# -- ticket economy -----------------------------------------------------------


def test_detective_ticket_transfers_to_mr_x(board):
    a, b, _c = find_taxi_path(board)
    # detective 1's turn; Mr. X parked far away so the move is not a capture.
    s = make_state(board, mr_x_pos=199, det_pos=[a], current_player=1)
    assert b != 199
    before = s.mr_x_wallet[Ticket.TAXI]
    s2 = apply_move(s, Move(Ticket.TAXI, b))
    assert s2.detective_wallets[0][Ticket.TAXI] == 10
    assert s2.mr_x_wallet[Ticket.TAXI] == before + 1  # used ticket handed to Mr. X


def test_mr_x_ticket_leaves_game(board):
    a, b, _c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0)
    before = s.mr_x_wallet[Ticket.TAXI]
    s2 = apply_move(s, Move(Ticket.TAXI, b))
    assert s2.mr_x_wallet[Ticket.TAXI] == before - 1  # spent, not recycled


# -- reveals ------------------------------------------------------------------


def test_reveal_on_third_move(board):
    a, b, _c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0, move_count=2)
    assert 3 in REVEAL_MOVES
    s2 = apply_move(s, Move(Ticket.TAXI, b))
    assert s2.mr_x_move_count == 3
    assert s2.revealed[3] == b
    assert s2.last_revealed == b
    # The detective now sees the revealed position.
    obs = observe(s2, "detective")
    assert obs.last_revealed_position == b
    assert obs.last_revealed_move == 3


def test_no_reveal_off_schedule(board):
    a, b, _c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0, move_count=0)
    s2 = apply_move(s, Move(Ticket.TAXI, b))  # move 1, not a reveal
    assert s2.revealed == {}
    assert observe(s2, "detective").last_revealed_position is None


def test_black_ticket_hidden_but_mode_logged(board):
    a, b, _c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0)
    s2 = apply_move(s, Move(Ticket.BLACK, b))
    obs = observe(s2, "detective")
    assert obs.mr_x_ticket_history == (Ticket.BLACK,)  # detectives see "black" was used
    assert obs.mr_x_position is None  # but not where he went (not a reveal)


# -- double move --------------------------------------------------------------


def test_double_move(board):
    a, b, c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0, double_moves=2)
    dm = DoubleMove(Move(Ticket.TAXI, b), Move(Ticket.TAXI, c))
    assert dm in legal_moves(s)
    s2 = apply_move(s, dm)
    assert s2.mr_x_pos == c
    assert s2.mr_x_move_count == 2
    assert s2.double_moves == 1
    assert s2.mr_x_wallet[Ticket.TAXI] == s.mr_x_wallet[Ticket.TAXI] - 2


def test_reveal_fires_on_a_double_move_leg(board):
    # Box 3 is a reveal box; a double move from box 2 fills boxes 3 and 4, so the reveal must
    # fire on the first leg even though the final move count (4) is not itself a reveal box.
    a, b, c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0,
                   move_count=2, double_moves=2)
    s2 = apply_move(s, DoubleMove(Move(Ticket.TAXI, b), Move(Ticket.TAXI, c)))
    assert s2.mr_x_move_count == 4
    assert s2.revealed[3] == b  # surfaced on the first leg
    assert s2.last_revealed == b


def test_no_double_when_card_exhausted(board):
    a, _b, _c = find_taxi_path(board)
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0, double_moves=0)
    assert all(not isinstance(m, DoubleMove) for m in legal_moves(s))


# -- win / lose ---------------------------------------------------------------


def test_detectives_win_on_capture(board):
    x = 1
    nbr = taxi_neighbors(board, x)[0]
    s = make_state(board, mr_x_pos=x, det_pos=[nbr], current_player=1)
    s2 = apply_move(s, Move(Ticket.TAXI, x))  # land on Mr. X
    assert s2.winner == "detectives"
    assert s2.is_terminal


def test_mr_x_wins_after_surviving_24_moves(board):
    a, b, _c = find_taxi_path(board)
    # Last detective about to finish their turn after Mr. X's 24th move.
    s = make_state(board, mr_x_pos=199, det_pos=[a], current_player=1, move_count=24)
    assert b != 199  # detective's move is not a capture
    s2 = apply_move(s, Move(Ticket.TAXI, b))
    assert s2.winner == "mr_x"


def test_mr_x_wins_when_all_detectives_stuck(board):
    a, b, _c = find_taxi_path(board)
    empty = Wallet({})
    s = make_state(board, mr_x_pos=a, det_pos=[199], current_player=0,
                   det_wallets=[empty])
    s2 = apply_move(s, Move(Ticket.TAXI, b))  # Mr. X moves; detective can't -> escape
    assert s2.winner == "mr_x"


def test_detectives_win_when_mr_x_cornered(board):
    # Surround Mr. X: detectives occupy every neighbour, so he is stuck by occupation
    # (regardless of tickets) when his turn comes back around.
    x, neighbors = find_min_degree_station(board)
    forbidden = {x, *neighbors}
    mover, dest = find_mover(board, forbidden)
    det_pos = [*neighbors, mover]  # blockers on every neighbour, plus one mover
    s = make_state(board, mr_x_pos=x, det_pos=det_pos,
                   current_player=len(det_pos), move_count=5)
    s2 = apply_move(s, Move(Ticket.TAXI, dest))  # the mover moves; blockers stay
    assert s2.winner == "detectives"
