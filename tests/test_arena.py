"""Arena smoke tests: the heuristics should decisively beat random on each side."""

import pytest

from scotland_yard.agents.heuristic import HeuristicDetective, HeuristicMrX
from scotland_yard.agents.random_agent import RandomAgent
from scotland_yard.arena import play_series
from scotland_yard.board import load_board


@pytest.fixture(scope="module")
def board():
    return load_board()


def _random_mr_x(rng):
    return RandomAgent(rng)


def _random_det(rng):
    return RandomAgent(rng)


def test_heuristic_detectives_beat_random_detectives(board):
    # Both hunt a random Mr. X; the heuristic should win far more often.
    rnd = play_series(board, "rnd-D", _random_mr_x, _random_det, games=40, seed=1)
    heu = play_series(board, "heu-D", _random_mr_x, lambda _r: HeuristicDetective(), games=40, seed=1)
    assert heu.detective_win_rate > rnd.detective_win_rate
    assert heu.detective_win_rate > 0.8  # observed ~100%


def test_heuristic_mr_x_evades_random_detectives(board):
    heu = play_series(board, "heu-X", lambda _r: HeuristicMrX(), _random_det, games=40, seed=2)
    assert heu.detective_win_rate < 0.2  # Mr. X escapes random detectives almost always
    assert heu.mean_mr_x_moves > 12  # survives well beyond a quick capture
