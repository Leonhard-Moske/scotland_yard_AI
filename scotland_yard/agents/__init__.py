"""Game-playing agents. A common interface lets every method plug into the same engine/arena."""

from .base import Agent
from .heuristic import HeuristicDetective, HeuristicMrX
from .random_agent import RandomAgent

__all__ = ["Agent", "RandomAgent", "HeuristicDetective", "HeuristicMrX"]
