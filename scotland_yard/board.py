"""The Scotland Yard board: a graph of 199 stations connected by typed transport edges.

The board is loaded from the data files in ``data/`` (sourced and verified from the open
dataset AlexElvers/scotland-yard-data). This module is the foundation of the whole project,
so it ships with a ``verify`` step that fails loudly if the map data is structurally wrong.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Expected structural facts about the standard Scotland Yard board, asserted by ``verify``.
EXPECTED_STATIONS = 199
EXPECTED_EDGE_COUNTS = {"taxi": 346, "bus": 99, "underground": 20, "water": 3}


class Transport(str, Enum):
    """A mode of transport. ``WATER`` (ferry) is usable only by Mr. X via a black ticket."""

    TAXI = "taxi"
    BUS = "bus"
    UNDERGROUND = "underground"
    WATER = "water"


# Transports a detective may ever use (no ferries).
DETECTIVE_TRANSPORTS = (Transport.TAXI, Transport.BUS, Transport.UNDERGROUND)
# Transports a black ticket can stand in for (any edge on the board).
BLACK_TRANSPORTS = (Transport.TAXI, Transport.BUS, Transport.UNDERGROUND, Transport.WATER)


@dataclass(frozen=True)
class Station:
    id: int
    x: int
    y: int
    transports: frozenset[Transport]


class Board:
    """An immutable view of the board graph.

    ``adjacency[station][transport]`` is the frozenset of stations reachable from ``station``
    using a single ``transport`` edge.
    """

    def __init__(
        self,
        stations: dict[int, Station],
        adjacency: dict[int, dict[Transport, frozenset[int]]],
    ) -> None:
        self.stations = stations
        self.adjacency = adjacency
        self._dist_cache: dict[int, dict[int, int]] = {}

    # -- queries ---------------------------------------------------------------

    def neighbors(self, station: int, transport: Transport) -> frozenset[int]:
        """Stations reachable from ``station`` via a single ``transport`` edge."""
        return self.adjacency[station].get(transport, frozenset())

    def moves_from(self, station: int) -> list[tuple[Transport, int]]:
        """All (transport, destination) pairs leaving ``station`` (includes ferries)."""
        out: list[tuple[Transport, int]] = []
        for transport, dests in self.adjacency[station].items():
            for dest in dests:
                out.append((transport, dest))
        return out

    def black_neighbors(self, station: int) -> frozenset[int]:
        """All stations reachable from ``station`` by any edge (what a black ticket allows)."""
        result: set[int] = set()
        for dests in self.adjacency[station].values():
            result |= dests
        return frozenset(result)

    def shortest_distances(
        self, source: int, transports: tuple[Transport, ...] = DETECTIVE_TRANSPORTS
    ) -> dict[int, int]:
        """BFS hop-distance from ``source`` to every reachable station using ``transports``.

        Defaults to the transports a detective may use (no ferry). Used by heuristic agents.
        """
        dist = {source: 0}
        queue: deque[int] = deque([source])
        while queue:
            node = queue.popleft()
            for transport in transports:
                for nbr in self.adjacency[node].get(transport, frozenset()):
                    if nbr not in dist:
                        dist[nbr] = dist[node] + 1
                        queue.append(nbr)
        return dist

    def distances_from(self, source: int) -> dict[int, int]:
        """Cached hop-distances from ``source`` over detective transports (taxi/bus/underground)."""
        cached = self._dist_cache.get(source)
        if cached is None:
            cached = self.shortest_distances(source, DETECTIVE_TRANSPORTS)
            self._dist_cache[source] = cached
        return cached

    def distance(self, a: int, b: int) -> int:
        """Detective-graph hop-distance between ``a`` and ``b`` (the whole board is connected)."""
        return self.distances_from(a)[b]

    # -- validation ------------------------------------------------------------

    def verify(self) -> None:
        """Assert the structural facts of the standard board; raise ``ValueError`` otherwise."""
        n = len(self.stations)
        if n != EXPECTED_STATIONS:
            raise ValueError(f"expected {EXPECTED_STATIONS} stations, got {n}")

        ids = set(self.stations)
        if ids != set(range(1, EXPECTED_STATIONS + 1)):
            missing = set(range(1, EXPECTED_STATIONS + 1)) - ids
            raise ValueError(f"station ids must be 1..{EXPECTED_STATIONS}; missing/extra: {missing}")

        # Count directed edges per transport and check symmetry.
        edge_counts: dict[str, int] = {t.value: 0 for t in Transport}
        for src, by_transport in self.adjacency.items():
            for transport, dests in by_transport.items():
                edge_counts[transport.value] += len(dests)
                for dest in dests:
                    if src not in self.adjacency[dest].get(transport, frozenset()):
                        raise ValueError(
                            f"asymmetric edge: {src}-{dest} ({transport.value}) not bidirectional"
                        )

        # Each undirected edge is counted twice above.
        for transport, expected in EXPECTED_EDGE_COUNTS.items():
            got = edge_counts[transport] // 2
            if got != expected:
                raise ValueError(f"expected {expected} {transport} edges, got {got}")

        # No isolated stations: every station must have at least a taxi route.
        for sid, station in self.stations.items():
            if Transport.TAXI not in station.transports:
                raise ValueError(f"station {sid} has no taxi transport")
            if not self.adjacency[sid]:
                raise ValueError(f"station {sid} is isolated (no edges)")


def load_board(data_dir: Path = DATA_DIR) -> Board:
    """Load and return the board from ``stations.txt`` and ``connections.txt``."""
    stations = _load_stations(data_dir / "stations.txt")
    adjacency = _load_connections(data_dir / "connections.txt", stations)
    return Board(stations, adjacency)


def _load_stations(path: Path) -> dict[int, Station]:
    stations: dict[int, Station] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        sid_s, x_s, y_s, types_s = line.split()
        transports = frozenset(Transport(t) for t in types_s.split(","))
        sid = int(sid_s)
        stations[sid] = Station(id=sid, x=int(x_s), y=int(y_s), transports=transports)
    return stations


def _load_connections(
    path: Path, stations: dict[int, Station]
) -> dict[int, dict[Transport, frozenset[int]]]:
    # Build mutable sets first, then freeze.
    mutable: dict[int, dict[Transport, set[int]]] = {
        sid: {t: set() for t in Transport} for sid in stations
    }
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        a_s, b_s, type_s = line.split()
        a, b = int(a_s), int(b_s)
        transport = Transport(type_s)
        # Connections are undirected; store both directions.
        mutable[a][transport].add(b)
        mutable[b][transport].add(a)
    return {
        sid: {t: frozenset(dests) for t, dests in by_t.items() if dests}
        for sid, by_t in mutable.items()
    }
