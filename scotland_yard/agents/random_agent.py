"""The baseline: pick a random legal move. Every later method must beat this.

Double moves are treated as a scarce tactical resource rather than picked uniformly: because the
two-leg combinations vastly outnumber single moves, a naive uniform pick would spend both of Mr. X's
double-move cards immediately. Instead we play a double only with a small probability when one is
available, which is both a saner baseline and avoids a confusing move-counter jump.
"""

from __future__ import annotations

import random

from ..observation import Observation
from ..state import DoubleMove, Move
from .base import Agent


class RandomAgent(Agent):
    def __init__(self, rng: random.Random | None = None, double_move_prob: float = 0.1):
        self.rng = rng or random.Random()
        self.double_move_prob = double_move_prob

    def choose(
        self, observation: Observation, legal_moves: list[Move | DoubleMove]
    ) -> Move | DoubleMove:
        singles = [m for m in legal_moves if not isinstance(m, DoubleMove)]
        doubles = [m for m in legal_moves if isinstance(m, DoubleMove)]
        if singles and doubles:
            if self.rng.random() < self.double_move_prob:
                return self.rng.choice(doubles)
            return self.rng.choice(singles)
        return self.rng.choice(legal_moves)  # only one kind available
