"""Naive heuristic agents (Phase 3, Part 1).

- ``HeuristicDetective`` (D1): partition the belief set among detectives by proximity; each detective
  heads for the graph centroid of its assigned cluster. Prefers plentiful tickets on ties.
- ``HeuristicMrX`` (X1): maximize the minimum distance to the nearest detective, tie-break by
  mobility; reserve black/double tickets for emergencies.

Both lean on ``Board.distance`` (cached BFS hop-distance over detective transports). Choices are
deterministic so games are reproducible.
"""

from __future__ import annotations

from ..observation import Observation
from ..state import DoubleMove, Move
from ..tickets import Ticket
from .base import Agent

# Lower = more plentiful / preferred to spend (detectives start with 11 taxi, 8 bus, 4 underground;
# black is reserved). Used to break ties between tickets that reach the same destination.
_TICKET_PRIORITY = {Ticket.TAXI: 0, Ticket.BUS: 1, Ticket.UNDERGROUND: 2, Ticket.BLACK: 3}


def partition_belief(board, detective_positions, belief) -> dict[int, list[int]]:
    """Assign each belief station to its nearest detective. Returns {detective_index: [stations]}.

    Shared by ``HeuristicDetective`` and the metrics, so both see the exact same partition.
    """
    clusters: dict[int, list[int]] = {i: [] for i in range(len(detective_positions))}
    for station in belief:
        best_i, best_d = 0, board.distance(detective_positions[0], station)
        for i in range(1, len(detective_positions)):
            d = board.distance(detective_positions[i], station)
            if d < best_d:
                best_i, best_d = i, d
        clusters[best_i].append(station)
    return clusters


def cluster_centroid(board, cluster) -> int | None:
    """Graph 1-median: the cluster node minimizing summed distance to the cluster (None if empty)."""
    if not cluster:
        return None
    return min(cluster, key=lambda c: (sum(board.distance(c, s) for s in cluster), c))


class HeuristicDetective(Agent):
    """Controls all detectives; acts for the detective whose turn it is (``current_player``)."""

    def reset(self, role, board, observation):
        super().reset(role, board, observation)
        self.board = board

    def choose(self, observation: Observation, legal_moves):
        board = self.board
        belief = observation.mr_x_belief
        positions = observation.detective_positions
        me = observation.current_player - 1
        my_pos = positions[me]

        if not belief:
            # No information yet (shouldn't normally happen) — make a cheap, deterministic move.
            return min(legal_moves, key=lambda m: (_TICKET_PRIORITY[m.ticket], m.dest))

        # Capture shortcut: if Mr. X's location is pinned down and we can step onto it, do.
        if len(belief) == 1:
            target_node = next(iter(belief))
            onto = [m for m in legal_moves if m.dest == target_node]
            if onto:
                return min(onto, key=lambda m: (_TICKET_PRIORITY[m.ticket], m.dest))

        # Partition the belief set: assign each possible station to its nearest detective.
        my_cluster = partition_belief(board, positions, belief)[me]
        if my_cluster:
            target = cluster_centroid(board, my_cluster)
        else:
            # No belief stations are "ours" — head toward the globally nearest possible station.
            target = min(belief, key=lambda s: (board.distance(my_pos, s), s))

        # Step toward the target; tie-break by plentiful ticket then lowest destination id.
        return min(legal_moves,
                   key=lambda m: (board.distance(m.dest, target), _TICKET_PRIORITY[m.ticket], m.dest))


class HeuristicMrX(Agent):
    def reset(self, role, board, observation):
        super().reset(role, board, observation)
        self.board = board

    def choose(self, observation: Observation, legal_moves):
        board = self.board
        pos = observation.mr_x_position
        dets = observation.detective_positions

        def safety(node: int) -> int:
            return min(board.distance(node, d) for d in dets)

        def mobility(node: int) -> int:
            return len(board.black_neighbors(node) - set(dets))

        # Higher is better; -dest makes the tie-break deterministic (lowest id wins under max()).
        def score(move) -> tuple[int, int, int]:
            return (safety(move.dest), mobility(move.dest), -move.dest)

        current = safety(pos)  # distance to the nearest detective right now
        nearest = current
        singles = [m for m in legal_moves if isinstance(m, Move)]
        doubles = [m for m in legal_moves if isinstance(m, DoubleMove)]
        plain = [m for m in singles if m.ticket is not Ticket.BLACK]
        black = [m for m in singles if m.ticket is Ticket.BLACK]

        plain_best = max(plain, key=score) if plain else None
        black_best = max(black, key=score) if black else None
        plain_safety = safety(plain_best.dest) if plain_best else -1
        black_safety = safety(black_best.dest) if black_best else -1
        best_single_safety = max(plain_safety, black_safety)

        # Emergency double-move: a detective is adjacent and no single move buys any distance.
        double_available = bool(doubles) and (observation.double_moves or 0) > 0
        if double_available and nearest <= 1 and best_single_safety <= current:
            return max(doubles,
                       key=lambda dm: (safety(dm.second.dest), mobility(dm.second.dest), -dm.second.dest))

        # Emergency black: in danger (hide the mode while fleeing) — flee to the best destination and
        # use a black ticket to reach it if possible.
        if nearest <= 2 and black:
            best = max(singles, key=score)
            blk_to_best = next((m for m in black if m.dest == best.dest), None)
            if blk_to_best is not None:
                return blk_to_best
            return self._cheapest_to(plain, best.dest) if best in plain else best

        # Otherwise reserve specials and play a plain move.
        if plain_best is not None:
            # Use black only if plain can't improve our distance but a black/ferry move can.
            if plain_safety <= current and black_best is not None and black_safety > plain_safety:
                return black_best
            return self._cheapest_to(plain, plain_best.dest)
        return black_best if black_best is not None else singles[0]

    @staticmethod
    def _cheapest_to(moves, dest):
        """Among ``moves`` reaching ``dest``, prefer the most plentiful ticket."""
        cands = [m for m in moves if m.dest == dest]
        return min(cands, key=lambda m: (_TICKET_PRIORITY[m.ticket], m.dest))
