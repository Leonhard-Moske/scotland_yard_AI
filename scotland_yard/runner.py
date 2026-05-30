"""Drive a game between two agents. Used by the CLI, tests, and (later) the arena."""

from __future__ import annotations

from dataclasses import dataclass

from .agents.base import Agent
from .belief import BeliefTracker, update_from_transition
from .board import Board
from .observation import observe
from .rules import apply_move, legal_moves
from .state import new_game


@dataclass(frozen=True)
class GameResult:
    winner: str  # "mr_x" | "detectives"
    mr_x_moves: int


def play_game(
    board: Board,
    mr_x_agent: Agent,
    detective_agent: Agent,
    mr_x_start: int,
    detective_starts: list[int],
) -> GameResult:
    """Play one full game; a single ``detective_agent`` controls all detectives (cooperative side)."""
    state = new_game(board, mr_x_start, detective_starts)
    tracker = BeliefTracker(board, state.detective_pos)
    mr_x_agent.reset("mr_x", board, observe(state, "mr_x"))
    detective_agent.reset("detective", board, observe(state, "detective", tracker.possible))

    while not state.is_terminal:
        if state.mr_x_to_move:
            agent, obs = mr_x_agent, observe(state, "mr_x")
        else:
            agent, obs = detective_agent, observe(state, "detective", tracker.possible)
        before = state
        state = apply_move(state, agent.choose(obs, legal_moves(state)))
        update_from_transition(tracker, before, state)

    return GameResult(winner=state.winner, mr_x_moves=state.mr_x_move_count)


def iter_game_states(board, mr_x_agent, detective_agent, mr_x_start, detective_starts):
    """Play a game, yielding ``(state, belief_tracker)`` after the start and after every ply.

    Shared by the renderer and the metrics recorder. Agents are reset here.
    """
    state = new_game(board, mr_x_start, detective_starts)
    tracker = BeliefTracker(board, state.detective_pos)
    mr_x_agent.reset("mr_x", board, observe(state, "mr_x"))
    detective_agent.reset("detective", board, observe(state, "detective", tracker.possible))
    yield state, tracker

    while not state.is_terminal:
        if state.mr_x_to_move:
            agent, obs = mr_x_agent, observe(state, "mr_x")
        else:
            agent, obs = detective_agent, observe(state, "detective", tracker.possible)
        before, state = state, apply_move(state, agent.choose(obs, legal_moves(state)))
        update_from_transition(tracker, before, state)
        yield state, tracker
