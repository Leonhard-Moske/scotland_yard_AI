"""Drive a game between two agents. Used by the CLI, tests, and (later) the arena."""

from __future__ import annotations

from dataclasses import dataclass

from .agents.base import Agent
from .belief import DEFAULT_ALPHA, DEFAULT_TEMPERATURE, BeliefTracker, WeightedBelief, update_from_transition
from .board import Board
from .observation import observe
from .rules import apply_move, legal_moves
from .state import new_game


@dataclass(frozen=True)
class GameResult:
    winner: str  # "mr_x" | "detectives"
    mr_x_moves: int


def _make_trackers(board, detective_pos, alpha, temperature):
    return (BeliefTracker(board, detective_pos),
            WeightedBelief(board, detective_pos, alpha=alpha, temperature=temperature))


def _observe(state, role, tracker, wbelief):
    belief = tracker.possible if role == "detective" else None
    return observe(state, role, belief, wbelief.dist)


def play_game(
    board: Board,
    mr_x_agent: Agent,
    detective_agent: Agent,
    mr_x_start: int,
    detective_starts: list[int],
    belief_alpha: float = DEFAULT_ALPHA,
    belief_temperature: float = DEFAULT_TEMPERATURE,
) -> GameResult:
    """Play one full game; a single ``detective_agent`` controls all detectives (cooperative side)."""
    state = new_game(board, mr_x_start, detective_starts)
    tracker, wbelief = _make_trackers(board, state.detective_pos, belief_alpha, belief_temperature)
    mr_x_agent.reset("mr_x", board, _observe(state, "mr_x", tracker, wbelief))
    detective_agent.reset("detective", board, _observe(state, "detective", tracker, wbelief))

    while not state.is_terminal:
        role = "mr_x" if state.mr_x_to_move else "detective"
        agent = mr_x_agent if state.mr_x_to_move else detective_agent
        before = state
        state = apply_move(state, agent.choose(_observe(state, role, tracker, wbelief), legal_moves(state)))
        update_from_transition(tracker, before, state)
        update_from_transition(wbelief, before, state)

    return GameResult(winner=state.winner, mr_x_moves=state.mr_x_move_count)


def iter_game_states(board, mr_x_agent, detective_agent, mr_x_start, detective_starts,
                     belief_alpha: float = DEFAULT_ALPHA, belief_temperature: float = DEFAULT_TEMPERATURE):
    """Play a game, yielding ``(state, belief_tracker)`` after the start and after every ply.

    Shared by the renderer and the metrics recorder. Agents are reset here.
    """
    state = new_game(board, mr_x_start, detective_starts)
    tracker, wbelief = _make_trackers(board, state.detective_pos, belief_alpha, belief_temperature)
    mr_x_agent.reset("mr_x", board, _observe(state, "mr_x", tracker, wbelief))
    detective_agent.reset("detective", board, _observe(state, "detective", tracker, wbelief))
    yield state, tracker

    while not state.is_terminal:
        role = "mr_x" if state.mr_x_to_move else "detective"
        agent = mr_x_agent if state.mr_x_to_move else detective_agent
        before, state = state, apply_move(state, agent.choose(_observe(state, role, tracker, wbelief),
                                                              legal_moves(state)))
        update_from_transition(tracker, before, state)
        update_from_transition(wbelief, before, state)
        yield state, tracker
