"""Quantitative analysis over many games: per-game traces, aggregate metrics, and plots.

    python -m scotland_yard.metrics out/ --games 200 --matchup heuristic

Writes PNG plots (distance-to-Mr.X over time, game-length histogram, belief-set size, D1 partition
size, D1 centroid spread) plus a summary. Metric helpers are reusable from tests/notebooks.
"""

from __future__ import annotations

import argparse
import random
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .agents.heuristic import cluster_centroid, partition_belief  # noqa: E402
from .board import load_board  # noqa: E402
from .runner import iter_game_states  # noqa: E402


@dataclass
class Snapshot:
    move_count: int
    mr_x_to_move: bool
    mr_x_pos: int
    detective_pos: tuple[int, ...]
    belief: frozenset[int]


@dataclass
class GameRecord:
    snapshots: list[Snapshot]
    winner: str
    length: int  # Mr. X moves survived


def record_game(board, mr_x_agent, detective_agent, mr_x_start, detective_starts) -> GameRecord:
    """Play a game and capture a snapshot after the start and after every ply."""
    snaps: list[Snapshot] = []
    last = None
    for state, tracker in iter_game_states(board, mr_x_agent, detective_agent, mr_x_start, detective_starts):
        snaps.append(Snapshot(state.mr_x_move_count, state.mr_x_to_move, state.mr_x_pos,
                              tuple(state.detective_pos), frozenset(tracker.possible)))
        last = state
    return GameRecord(snaps, last.winner, last.mr_x_move_count)


def _round_snapshots(record: GameRecord) -> list[Snapshot]:
    """One snapshot per round at a consistent phase: the start of each Mr. X turn."""
    return [s for s in record.snapshots if s.mr_x_to_move]


# -- per-game time series (move_count -> value) -------------------------------


def distance_series(board, record: GameRecord, reducer) -> dict[int, float]:
    out: dict[int, float] = {}
    for s in _round_snapshots(record):
        out[s.move_count] = reducer([board.distance(d, s.mr_x_pos) for d in s.detective_pos])
    return out


def belief_size_series(record: GameRecord) -> dict[int, float]:
    return {s.move_count: float(len(s.belief)) for s in _round_snapshots(record)}


def partition_size_series(board, record: GameRecord) -> dict[int, float]:
    out: dict[int, float] = {}
    for s in _round_snapshots(record):
        clusters = partition_belief(board, s.detective_pos, s.belief)
        out[s.move_count] = statistics.mean(len(c) for c in clusters.values())
    return out


def centroid_spread_series(board, record: GameRecord) -> dict[int, float]:
    """Mean over detectives of the mean distance from each cluster's centroid to its members."""
    out: dict[int, float] = {}
    for s in _round_snapshots(record):
        clusters = partition_belief(board, s.detective_pos, s.belief)
        spreads = []
        for cluster in clusters.values():
            if cluster:
                centroid = cluster_centroid(board, cluster)
                spreads.append(statistics.mean(board.distance(centroid, x) for x in cluster))
        out[s.move_count] = statistics.mean(spreads) if spreads else 0.0
    return out


def _aggregate(series_list: list[dict[int, float]]) -> tuple[list[int], list[float]]:
    """Average per-game series by move_count across games of varying length."""
    by_move: dict[int, list[float]] = defaultdict(list)
    for series in series_list:
        for move, value in series.items():
            by_move[move].append(value)
    moves = sorted(by_move)
    return moves, [statistics.mean(by_move[m]) for m in moves]


# -- orchestration & plots ----------------------------------------------------


def analyze(board, mr_x_fn, detective_fn, games: int = 100, seed: int = 0,
            out_dir: str | Path = "analysis") -> tuple[Path, str]:
    """Record ``games`` games and write the metric plots + a text summary to ``out_dir``."""
    rng = random.Random(seed)
    records: list[GameRecord] = []
    for _ in range(games):
        starts = rng.sample(sorted(board.stations), 4)
        records.append(record_game(board, mr_x_fn(rng), detective_fn(rng), starts[0], starts[1:]))

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    near = _aggregate([distance_series(board, r, min) for r in records])
    mean = _aggregate([distance_series(board, r, statistics.mean) for r in records])
    _line_plot(out_dir / "distance_over_time.png", "Detective → Mr. X distance over time",
               "Mr. X move", "graph distance",
               [(*near, "nearest detective"), (*mean, "mean detective")])

    _hist_plot(out_dir / "game_length_hist.png", "Game length (Mr. X moves survived)",
               "Mr. X moves", "games", [r.length for r in records])

    _line_plot(out_dir / "belief_size_over_time.png", "Belief-set size over time",
               "Mr. X move", "possible Mr. X stations", [(*_aggregate([belief_size_series(r) for r in records]), "belief size")])

    _line_plot(out_dir / "partition_size_over_time.png", "D1 mean partition size over time",
               "Mr. X move", "mean stations per detective",
               [(*_aggregate([partition_size_series(board, r) for r in records]), "cluster size")])

    _line_plot(out_dir / "centroid_spread_over_time.png", "D1 centroid spread over time",
               "Mr. X move", "mean distance centroid → cluster",
               [(*_aggregate([centroid_spread_series(board, r) for r in records]), "spread")])

    det_wins = sum(r.winner == "detectives" for r in records)
    summary = (f"{games} games (seed {seed})\n"
               f"detective win-rate: {det_wins / games:.1%}\n"
               f"mean game length (Mr. X moves): {statistics.mean(r.length for r in records):.1f}\n")
    (out_dir / "summary.txt").write_text(summary)
    return out_dir, summary


def _line_plot(path, title, xlabel, ylabel, series) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    for xs, ys, label in series:
        ax.plot(xs, ys, marker="o", markersize=3, label=label)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def _hist_plot(path, title, xlabel, ylabel, values) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(values, bins=range(0, 26), color="#1f77b4", edgecolor="white")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def main(argv: list[str] | None = None) -> None:
    from .agents.heuristic import HeuristicDetective, HeuristicMrX
    from .agents.random_agent import RandomAgent

    parser = argparse.ArgumentParser(description="Analyse Scotland Yard games and write metric plots.")
    parser.add_argument("out_dir", help="directory to write plots into")
    parser.add_argument("--games", type=int, default=100, help="number of games (default 100)")
    parser.add_argument("--seed", type=int, default=0, help="RNG seed")
    parser.add_argument("--matchup", choices=["heuristic", "random", "mixed"], default="heuristic",
                        help="heuristic (both), random (both), or mixed (heuristic X vs random D)")
    args = parser.parse_args(argv)

    if args.matchup == "random":
        mr_x_fn, det_fn = (lambda rng: RandomAgent(rng)), (lambda rng: RandomAgent(rng))
    elif args.matchup == "mixed":
        mr_x_fn, det_fn = (lambda _r: HeuristicMrX()), (lambda rng: RandomAgent(rng))
    else:
        mr_x_fn, det_fn = (lambda _r: HeuristicMrX()), (lambda _r: HeuristicDetective())

    out, summary = analyze(load_board(), mr_x_fn, det_fn, games=args.games, seed=args.seed,
                           out_dir=args.out_dir)
    print(summary)
    print(f"plots written to {out}/")


if __name__ == "__main__":
    main()
