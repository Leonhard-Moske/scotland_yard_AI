"""Metric helpers and the analysis pipeline."""

import pytest

from scotland_yard.agents.heuristic import (
    HeuristicDetective,
    HeuristicMrX,
    cluster_centroid,
    partition_belief,
)
from scotland_yard.agents.random_agent import RandomAgent
from scotland_yard.board import load_board

pytest.importorskip("matplotlib")

from scotland_yard.metrics import analyze, distance_series, record_game  # noqa: E402


@pytest.fixture(scope="module")
def board():
    return load_board()


def test_partition_covers_belief_exactly_once(board):
    belief = set(range(1, 60))
    positions = (1, 100, 150)
    clusters = partition_belief(board, positions, belief)
    assigned = [s for c in clusters.values() for s in c]
    assert sorted(assigned) == sorted(belief)  # every station assigned exactly once
    assert set(clusters) == {0, 1, 2}


def test_partition_assigns_to_nearest(board):
    # A station should land in the cluster of the detective closest to it.
    belief = {42}
    positions = (1, 100, 150)
    clusters = partition_belief(board, positions, belief)
    nearest = min(range(3), key=lambda i: board.distance(positions[i], 42))
    assert clusters[nearest] == [42]


def test_centroid_in_cluster_or_none(board):
    cluster = [1, 2, 3, 46]
    assert cluster_centroid(board, cluster) in cluster
    assert cluster_centroid(board, []) is None


def test_record_game_length_matches_snapshots(board):
    record = record_game(board, RandomAgent(__import__("random").Random(0)),
                         HeuristicDetective(), 1, [50, 100, 150])
    assert record.winner in ("mr_x", "detectives")
    assert record.length == record.snapshots[-1].move_count


def test_distance_series_is_nonnegative(board):
    import random
    record = record_game(board, RandomAgent(random.Random(0)), HeuristicDetective(), 1, [50, 100, 150])
    series = distance_series(board, record, min)
    assert all(v >= 0 for v in series.values())


def test_analyze_writes_all_plots(board, tmp_path):
    out, summary = analyze(board, lambda rng: RandomAgent(rng), lambda _r: HeuristicDetective(),
                           games=5, seed=0, out_dir=tmp_path / "analysis")
    expected = [
        "distance_over_time.png",
        "survival_curve.png",
        "game_length_hist.png",
        "belief_size_over_time.png",
        "partition_size_over_time.png",
        "centroid_spread_over_time.png",
        "detective_spread_over_time.png",
        "mr_x_mobility_over_time.png",
        "ticket_economy_over_time.png",
        "summary.txt",
        "report.md",
    ]
    for name in expected:
        assert (out / name).exists() and (out / name).stat().st_size > 0
    assert "detective win-rate" in summary
    report = (out / "report.md").read_text()
    assert "Matchup:" in report and "RandomAgent" in report and "HeuristicDetective" in report
