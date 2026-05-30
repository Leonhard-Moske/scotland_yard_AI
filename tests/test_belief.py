"""Belief tracker: correctness and the key invariant (true position never excluded)."""

import math
import random

import pytest

from scotland_yard.belief import BeliefTracker, WeightedBelief, update_from_transition
from scotland_yard.board import Transport, load_board
from scotland_yard.rules import apply_move, legal_moves
from scotland_yard.state import new_game
from scotland_yard.tickets import Ticket


@pytest.fixture(scope="module")
def board():
    return load_board()


def test_initial_belief_excludes_detectives(board):
    tracker = BeliefTracker(board, [10, 20, 30])
    assert 10 not in tracker.possible
    assert len(tracker) == 199 - 3


def test_reveal_collapses_belief(board):
    tracker = BeliefTracker(board, [10, 20, 30])
    tracker.mr_x_moved(Ticket.TAXI, [10, 20, 30], revealed=42)
    assert tracker.possible == {42}


def test_taxi_move_stays_within_taxi_neighbours(board):
    tracker = BeliefTracker(board, [])
    tracker.possible = {5}
    tracker.mr_x_moved(Ticket.TAXI, [])
    assert tracker.possible == set(board.neighbors(5, Transport.TAXI))


def test_true_position_always_in_belief(board):
    """Over many random games, the tracker must never exclude Mr. X's real square."""
    rng = random.Random(7)
    for _ in range(300):
        starts = rng.sample(sorted(board.stations), 4)
        state = new_game(board, starts[0], starts[1:])
        tracker = BeliefTracker(board, state.detective_pos)
        assert state.mr_x_pos in tracker.possible
        while not state.is_terminal:
            before = state
            after = apply_move(state, rng.choice(legal_moves(state)))
            if before.mr_x_to_move:
                for idx in range(len(before.travel_log), len(after.travel_log)):
                    ticket, _pos = after.travel_log[idx]
                    tracker.mr_x_moved(ticket, before.detective_pos, after.revealed.get(idx + 1))
            else:
                tracker.detectives_moved(after.detective_pos)
            if not after.is_terminal or after.winner == "mr_x":
                assert after.mr_x_pos in tracker.possible
            state = after


# -- weighted (probabilistic) belief ------------------------------------------


def test_weighted_belief_initial(board):
    wb = WeightedBelief(board, [10, 20, 30])
    assert abs(sum(wb.dist.values()) - 1.0) < 1e-9
    assert 10 not in wb.dist
    assert math.isclose(wb.entropy(), math.log2(199 - 3), rel_tol=1e-9)


def test_weighted_reveal_collapses(board):
    wb = WeightedBelief(board, [10, 20, 30])
    wb.mr_x_moved(Ticket.TAXI, [10, 20, 30], revealed=42)
    assert wb.dist == {42: 1.0}
    assert wb.entropy() == 0.0


def test_weighted_support_matches_set_belief(board):
    """The distribution's support must equal the set tracker's possible set throughout a game."""
    rng = random.Random(11)
    for _ in range(40):
        starts = rng.sample(sorted(board.stations), 4)
        state = new_game(board, starts[0], starts[1:])
        st = BeliefTracker(board, state.detective_pos)
        wb = WeightedBelief(board, state.detective_pos)
        assert wb.support == st.possible
        while not state.is_terminal:
            before = state
            state = apply_move(state, rng.choice(legal_moves(state)))
            update_from_transition(st, before, state)
            update_from_transition(wb, before, state)
            assert wb.support == st.possible
            assert not wb.dist or abs(sum(wb.dist.values()) - 1.0) < 1e-9
