"""Behavioural tests for the naive heuristic agents."""

import pytest

from scotland_yard.agents.heuristic import HeuristicDetective, HeuristicMrX
from scotland_yard.board import Transport, load_board
from scotland_yard.observation import observe
from scotland_yard.rules import legal_moves
from scotland_yard.state import DoubleMove, GameState, Move
from scotland_yard.tickets import DETECTIVE_START, Ticket, Wallet, mr_x_start


@pytest.fixture(scope="module")
def board():
    return load_board()


def make_state(board, mr_x_pos, det_pos, *, current_player=0, move_count=0, double_moves=2):
    n = len(det_pos)
    return GameState(
        board=board,
        num_detectives=n,
        mr_x_pos=mr_x_pos,
        mr_x_wallet=Wallet(mr_x_start(n)),
        double_moves=double_moves,
        detective_pos=list(det_pos),
        detective_wallets=[Wallet(DETECTIVE_START) for _ in range(n)],
        mr_x_move_count=move_count,
        current_player=current_player,
    )


def safety(board, node, dets):
    return min(board.distance(node, d) for d in dets)


# -- detectives ---------------------------------------------------------------


def test_detective_captures_pinned_adjacent_mr_x(board):
    x = 1
    nbr = sorted(board.neighbors(x, Transport.TAXI))[0]
    state = make_state(board, mr_x_pos=x, det_pos=[nbr], current_player=1)
    agent = HeuristicDetective()
    agent.reset("detective", board, observe(state, "detective", {x}))
    move = agent.choose(observe(state, "detective", {x}), legal_moves(state))
    assert move.dest == x  # belief pinned to x and adjacent -> step onto it


def test_detective_prefers_plentiful_ticket(board):
    # Find a station pair joined by BOTH a taxi and a bus edge, so two tickets reach the same dest.
    dual = next(
        ((a, b) for a in sorted(board.stations)
         for b in sorted(board.neighbors(a, Transport.TAXI) & board.neighbors(a, Transport.BUS))),
        None,
    )
    if dual is None:
        pytest.skip("no taxi+bus parallel edge on this board")
    a, b = dual
    state = make_state(board, mr_x_pos=b, det_pos=[a], current_player=1)
    agent = HeuristicDetective()
    agent.reset("detective", board, observe(state, "detective", {b}))
    move = agent.choose(observe(state, "detective", {b}), legal_moves(state))
    assert move.dest == b
    assert move.ticket is Ticket.TAXI  # taxi is more plentiful than bus


# -- Mr. X --------------------------------------------------------------------


def test_mr_x_flees_to_max_safety_when_clear(board):
    x = 1
    far = max(board.distances_from(x), key=lambda s: board.distances_from(x)[s])  # >=4 away, no danger
    state = make_state(board, mr_x_pos=x, det_pos=[far], current_player=0)
    agent = HeuristicMrX()
    agent.reset("mr_x", board, observe(state, "mr_x"))
    moves = legal_moves(state)
    move = agent.choose(observe(state, "mr_x"), moves)
    singles = [m for m in moves if isinstance(m, Move)]
    best = max(safety(board, m.dest, [far]) for m in singles)
    assert isinstance(move, Move)
    assert move.ticket is not Ticket.BLACK  # specials reserved when not in danger
    assert safety(board, move.dest, [far]) == best
    assert safety(board, move.dest, [far]) >= safety(board, x, [far])


def test_mr_x_uses_black_when_in_danger(board):
    x = 1
    dist = board.distances_from(x)
    near = next(s for s in sorted(dist) if dist[s] == 2)  # within danger range, escape still exists
    state = make_state(board, mr_x_pos=x, det_pos=[near], current_player=0)
    agent = HeuristicMrX()
    agent.reset("mr_x", board, observe(state, "mr_x"))
    move = agent.choose(observe(state, "mr_x"), legal_moves(state))
    assert isinstance(move, Move)
    assert move.ticket is Ticket.BLACK  # hide the mode while fleeing


def test_mr_x_doubles_when_cornered(board):
    # Surround Mr. X so no single move improves his distance, with a detective adjacent.
    x = min(board.stations, key=lambda s: len(board.black_neighbors(s)))
    nbrs = sorted(board.black_neighbors(x))
    n1, n2 = nbrs[0], nbrs[1]
    det2 = next((d for d in sorted(board.neighbors(n2, Transport.TAXI)) if d not in (x, n1, n2)), None)
    if det2 is None:
        pytest.skip("could not construct a cornered position")
    state = make_state(board, mr_x_pos=x, det_pos=[n1, det2], current_player=0, double_moves=2)
    agent = HeuristicMrX()
    agent.reset("mr_x", board, observe(state, "mr_x"))
    move = agent.choose(observe(state, "mr_x"), legal_moves(state))
    assert isinstance(move, DoubleMove)
