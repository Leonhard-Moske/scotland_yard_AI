"""Smoke tests for the graphical renderer (skipped if matplotlib isn't installed)."""

import pytest

from scotland_yard.board import load_board
from scotland_yard.state import new_game

pytest.importorskip("matplotlib")

from scotland_yard.belief import BeliefTracker  # noqa: E402
from scotland_yard.render import render_paths, render_state  # noqa: E402


@pytest.fixture(scope="module")
def board():
    return load_board()


def test_render_state_writes_image(board, tmp_path):
    state = new_game(board, 1, [50, 100, 150])
    out = render_state(state, tmp_path / "state.png", belief=BeliefTracker(board, state.detective_pos))
    assert out.exists() and out.stat().st_size > 0


def test_render_detective_view_hides_mr_x(board, tmp_path):
    # Pure detective view should still render (no true Mr. X marker).
    state = new_game(board, 1, [50, 100, 150])
    out = render_state(state, tmp_path / "det.png", show_mr_x=False)
    assert out.exists() and out.stat().st_size > 0


def test_render_state_with_partition(board, tmp_path):
    state = new_game(board, 1, [50, 100, 150])
    partition = {0: [10, 11, 12], 1: [120, 121], 2: [160]}
    out = render_state(state, tmp_path / "part.png", partition=partition)
    assert out.exists() and out.stat().st_size > 0


def test_render_paths(board, tmp_path):
    mr_x_path = [1, 2, 3, 4]
    detective_paths = [[50, 49, 48, 47], [100, 101, 102, 103], [150, 151, 152, 153]]
    out = render_paths(board, mr_x_path, detective_paths, tmp_path / "paths.png")
    assert out.exists() and out.stat().st_size > 0
