"""The baseline: pick a uniformly random legal move. Every later method must beat this."""

from __future__ import annotations

import random

from ..observation import Observation
from ..state import DoubleMove, Move
from .base import Agent


class RandomAgent(Agent):
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()

    def choose(
        self, observation: Observation, legal_moves: list[Move | DoubleMove]
    ) -> Move | DoubleMove:
        return self.rng.choice(legal_moves)
