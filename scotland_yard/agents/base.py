"""The agent interface every method implements.

An agent is given its (role-masked) observation and the list of legal moves for its current turn,
and returns one of those moves. The driver computes legal moves from the true state, so agents
never need — and detectives must never be handed — Mr. X's hidden position. Stateful agents (belief
trackers, search) can use ``reset`` to initialise per game.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..observation import Observation
from ..state import DoubleMove, Move


class Agent(ABC):
    role: str = ""

    def reset(self, role: str, board, observation: Observation) -> None:
        """Called once at the start of a game. ``role`` is "mr_x" or "detective"."""
        self.role = role

    @abstractmethod
    def choose(
        self, observation: Observation, legal_moves: list[Move | DoubleMove]
    ) -> Move | DoubleMove:
        """Return one of ``legal_moves``."""
        raise NotImplementedError
