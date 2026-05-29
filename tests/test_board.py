"""Verification of the map data — the anti-bug guard for the whole project."""

import pytest

from scotland_yard.board import (
    DETECTIVE_TRANSPORTS,
    Transport,
    load_board,
)


@pytest.fixture(scope="module")
def board():
    return load_board()


def test_verify_passes(board):
    # Raises ValueError if the map is structurally wrong.
    board.verify()


def test_station_count(board):
    assert len(board.stations) == 199
    assert set(board.stations) == set(range(1, 200))


def test_edge_counts(board):
    counts = {t.value: 0 for t in Transport}
    for by_transport in board.adjacency.values():
        for transport, dests in by_transport.items():
            counts[transport.value] += len(dests)
    # Stored both directions, so each undirected edge counts twice.
    undirected = {k: v // 2 for k, v in counts.items()}
    assert undirected == {"taxi": 346, "bus": 99, "underground": 20, "water": 3}


def test_underground_station_count(board):
    underground = [s for s in board.stations.values() if Transport.UNDERGROUND in s.transports]
    assert len(underground) == 14


def test_edges_are_symmetric(board):
    for src, by_transport in board.adjacency.items():
        for transport, dests in by_transport.items():
            for dest in dests:
                assert src in board.neighbors(dest, transport)


def test_known_connections(board):
    # Spot-checks from the source data.
    assert 46 in board.neighbors(1, Transport.UNDERGROUND)
    assert 115 in board.neighbors(108, Transport.WATER)


def test_every_station_reachable_by_detective(board):
    # The whole board is connected via taxi/bus/underground from station 1.
    dist = board.shortest_distances(1, DETECTIVE_TRANSPORTS)
    assert len(dist) == 199


def test_black_neighbors_superset(board):
    # Black-ticket reach is the union of all transport edges, incl. ferry where present.
    assert board.black_neighbors(108) >= board.neighbors(108, Transport.WATER)
