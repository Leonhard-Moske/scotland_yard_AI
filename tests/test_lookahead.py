"""Lookahead detective (D2) behaviour."""

import pytest

from scotland_yard.agents.lookahead import LookaheadDetective, LookaheadMrX
from scotland_yard.agents.random_agent import RandomAgent
from scotland_yard.arena import play_series
from scotland_yard.board import Transport, load_board
from scotland_yard.observation import observe
from scotland_yard.rules import legal_moves
from scotland_yard.state import DoubleMove, GameState
from scotland_yard.tickets import DETECTIVE_START, Ticket, Wallet, mr_x_start


@pytest.fixture(scope="module")
def board():
    return load_board()


def make_state(board, mr_x_pos, det_pos, *, current_player=0):
    n = len(det_pos)
    return GameState(
        board=board, num_detectives=n, mr_x_pos=mr_x_pos, mr_x_wallet=Wallet(mr_x_start(n)),
        double_moves=2, detective_pos=list(det_pos),
        detective_wallets=[Wallet(DETECTIVE_START) for _ in range(n)], current_player=current_player,
    )


def _det_obs(board, state, support, dist):
    return observe(state, "detective", support, dist)


def test_lookahead_captures_pinned_adjacent(board):
    x = 1
    nbr = sorted(board.neighbors(x, Transport.TAXI))[0]
    state = make_state(board, mr_x_pos=x, det_pos=[nbr], current_player=1)
    obs = _det_obs(board, state, {x}, {x: 1.0})
    agent = LookaheadDetective(depth=1)
    agent.reset("detective", board, obs)
    assert agent.choose(obs, legal_moves(state)).dest == x


@pytest.mark.parametrize("leaf", ["coverage", "entropy"])
@pytest.mark.parametrize("depth", [1, 2])
def test_lookahead_returns_legal_move(board, depth, leaf):
    belief = set(range(40, 60))
    dist = {s: 1 / len(belief) for s in belief}
    state = make_state(board, mr_x_pos=50, det_pos=[1, 100, 150], current_player=1)
    obs = _det_obs(board, state, belief, dist)
    agent = LookaheadDetective(depth=depth, leaf=leaf)
    agent.reset("detective", board, obs)
    moves = legal_moves(state)
    assert agent.choose(obs, moves) in moves


def test_lookahead_detectives_beat_random_mr_x(board):
    r = play_series(board, "la", lambda rng: RandomAgent(rng),
                    lambda _r: LookaheadDetective(depth=1), games=30, seed=3)
    assert r.detective_win_rate > 0.8


# -- X2 (lookahead Mr. X) -----------------------------------------------------


def _mr_x_obs(board, state, dist):
    return observe(state, "mr_x", belief_dist=dist)


def test_lookahead_mr_x_flees(board):
    # One adjacent detective; Mr. X should not stand still into capture and should keep distance.
    x = 1
    nbr = sorted(board.neighbors(x, Transport.TAXI))[0]
    state = make_state(board, mr_x_pos=x, det_pos=[nbr], current_player=0)
    dist = {x: 1.0}
    obs = _mr_x_obs(board, state, dist)
    agent = LookaheadMrX(depth=2)
    agent.reset("mr_x", board, obs)
    move = agent.choose(obs, legal_moves(state))
    dests = ([move.first.dest, move.second.dest] if isinstance(move, DoubleMove) else [move.dest])
    assert nbr not in dests  # never step onto the detective


@pytest.mark.parametrize("model", ["belief", "adversarial"])
def test_lookahead_mr_x_returns_legal(board, model):
    state = make_state(board, mr_x_pos=100, det_pos=[1, 50, 150], current_player=0)
    belief = set(range(90, 120))
    dist = {s: 1 / len(belief) for s in belief}
    obs = _mr_x_obs(board, state, dist)
    agent = LookaheadMrX(depth=2, detective_model=model)
    agent.reset("mr_x", board, obs)
    moves = legal_moves(state)
    assert agent.choose(obs, moves) in moves


def test_lookahead_mr_x_beats_random_detectives(board):
    r = play_series(board, "lax", lambda _r: LookaheadMrX(depth=1),
                    lambda rng: RandomAgent(rng), games=30, seed=4)
    assert r.detective_win_rate < 0.2  # Mr. X escapes random detectives almost always
