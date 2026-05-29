"""Agents and the game runner."""

import random

import pytest

from scotland_yard.agents.random_agent import RandomAgent
from scotland_yard.board import load_board
from scotland_yard.rules import legal_moves
from scotland_yard.runner import play_game
from scotland_yard.state import DoubleMove, new_game


@pytest.fixture(scope="module")
def board():
    return load_board()


def test_random_agent_returns_a_legal_move(board):
    rng = random.Random(0)
    state = new_game(board, 1, [50, 100, 150])
    moves = legal_moves(state)
    chosen = RandomAgent(rng).choose(None, moves)
    assert chosen in moves


def test_random_agent_uses_doubles_sparingly(board):
    # On Mr. X's first turn doubles vastly outnumber singles; a uniform pick would almost always
    # double. The baseline should instead pick singles most of the time.
    state = new_game(board, 1, [50, 100, 150])
    moves = legal_moves(state)
    assert any(isinstance(m, DoubleMove) for m in moves)  # doubles are available
    agent = RandomAgent(random.Random(0), double_move_prob=0.1)
    picks = [agent.choose(None, moves) for _ in range(300)]
    doubles = sum(isinstance(m, DoubleMove) for m in picks)
    assert doubles < 90  # was ~92% under a naive uniform pick


def test_play_game_terminates_with_a_winner(board):
    rng = random.Random(1)
    for seed in range(20):
        starts = random.Random(seed).sample(sorted(board.stations), 4)
        result = play_game(board, RandomAgent(rng), RandomAgent(rng), starts[0], starts[1:])
        assert result.winner in ("mr_x", "detectives")
        assert result.mr_x_moves <= 24
