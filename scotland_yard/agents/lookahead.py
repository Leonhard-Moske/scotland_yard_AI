"""Lookahead search agents (Phase 3, Part 2).

- ``LookaheadDetective`` (D2): a depth-limited *expected-capture-time* search over the probabilistic
  belief. At each round the detectives cover some belief mass (capture probability ``c``); if not
  caught, Mr. X's belief is propagated by the tunable transition model and the detectives respond
  greedily, recursing. The horizon leaf estimates remaining time by expected coverage distance
  (default) or belief perplexity (entropy). Depth 1 reduces to "maximize capture probability, then
  minimize coverage".

``X2`` (Mr. X lookahead) is added in the next step.
"""

from __future__ import annotations

from ..belief import (
    DEFAULT_ALPHA,
    DEFAULT_TEMPERATURE,
    entropy,
    normalized,
    predictive_step,
)
from ..board import DETECTIVE_TRANSPORTS
from .base import Agent
from .heuristic import cluster_centroid, partition_belief


class LookaheadDetective(Agent):
    def __init__(self, depth: int = 1, leaf: str = "coverage",
                 alpha: float = DEFAULT_ALPHA, temperature: float = DEFAULT_TEMPERATURE):
        self.depth = depth
        self.leaf = leaf  # "coverage" | "entropy"
        self.alpha = alpha
        self.temperature = temperature

    def reset(self, role, board, observation):
        super().reset(role, board, observation)
        self.board = board

    def choose(self, observation, legal_moves):
        dist = observation.mr_x_belief_dist or {}
        positions = list(observation.detective_positions)
        me = observation.current_player - 1
        if not dist:
            return min(legal_moves, key=lambda m: m.dest)
        # Minimize expected capture time; the moving detective tries each option, others held fixed.
        return min(legal_moves, key=lambda m: self._move_value(dist, positions, me, m))

    def _move_value(self, dist, positions, me, move):
        new_positions = list(positions)
        new_positions[me] = move.dest
        return self._expected_time(dist, new_positions, self.depth)

    def _expected_time(self, dist, positions, depth):
        """Expected rounds until capture from this belief, detectives at ``positions``."""
        occupied = set(positions)
        captured = sum(p for s, p in dist.items() if s in occupied)
        remaining = normalized({s: p for s, p in dist.items() if s not in occupied})
        if depth <= 0 or captured >= 1.0 - 1e-9 or not remaining:
            return (1 - captured) * (1 + self._leaf(remaining, positions))
        # Mr. X moves (predictive), then detectives respond greedily; recurse.
        propagated = predictive_step(self.board, remaining, positions, self.alpha, self.temperature)
        next_positions = self._greedy_detectives(propagated, positions)
        return (1 - captured) * (1 + self._expected_time(propagated, next_positions, depth - 1))

    def _leaf(self, dist, positions):
        if not dist:
            return 0.0
        if self.leaf == "entropy":
            return 2 ** entropy(dist)  # effective number of locations (perplexity)
        return sum(p * min(self.board.distance(s, det) for det in positions)
                   for s, p in dist.items())

    def _greedy_detectives(self, dist, positions):
        """Rollout policy: assume detectives keep playing D1 (partition the belief, head for each
        cluster's centroid). This keeps them spread instead of all clumping on one station."""
        if not dist:
            return positions
        support = list(dist)
        clusters = partition_belief(self.board, positions, support)
        moved = []
        for i, pos in enumerate(positions):
            cluster = clusters[i]
            target = (cluster_centroid(self.board, cluster) if cluster
                      else min(support, key=lambda s: self.board.distance(pos, s)))
            options = {pos}
            for t in DETECTIVE_TRANSPORTS:
                options |= self.board.neighbors(pos, t)
            moved.append(min(options, key=lambda n: self.board.distance(n, target)))
        return moved
