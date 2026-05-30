"""Quantitative analysis over many games: per-game traces, aggregate metrics, plots, and a report.

    python -m scotland_yard.metrics out/ --games 200 --matchup heuristic

Writes PNG plots and a ``report.md`` that embeds them with the full simulation parameters (matchup,
games, seed, win-rate, game length). Every aggregated curve is a mean over all games with a ±1 std
band, labelled as such. Metric helpers are reusable from tests/notebooks.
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
from .tickets import Ticket  # noqa: E402

_TICKET_TYPES = (Ticket.TAXI, Ticket.BUS, Ticket.UNDERGROUND)


@dataclass
class Snapshot:
    move_count: int
    mr_x_to_move: bool
    mr_x_pos: int
    detective_pos: tuple[int, ...]
    belief: frozenset[int]
    detective_tickets: tuple[tuple[int, int, int], ...]  # (taxi, bus, underground) per detective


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
        tickets = tuple((w[Ticket.TAXI], w[Ticket.BUS], w[Ticket.UNDERGROUND])
                        for w in state.detective_wallets)
        snaps.append(Snapshot(state.mr_x_move_count, state.mr_x_to_move, state.mr_x_pos,
                              tuple(state.detective_pos), frozenset(tracker.possible), tickets))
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


def detective_spread_series(board, record: GameRecord) -> dict[int, float]:
    """Mean pairwise graph-distance between detectives — are they fanned out or clumped?"""
    out: dict[int, float] = {}
    for s in _round_snapshots(record):
        pts = s.detective_pos
        pairs = [board.distance(pts[i], pts[j]) for i in range(len(pts)) for j in range(i + 1, len(pts))]
        out[s.move_count] = statistics.mean(pairs) if pairs else 0.0
    return out


def mr_x_mobility_series(board, record: GameRecord) -> dict[int, float]:
    """Number of free neighbouring stations Mr. X has — how cornered is he?"""
    return {s.move_count: float(len(board.black_neighbors(s.mr_x_pos) - set(s.detective_pos)))
            for s in _round_snapshots(record)}


def ticket_series(record: GameRecord, ticket_index: int) -> dict[int, float]:
    """Mean detective tickets remaining of one type (0=taxi, 1=bus, 2=underground)."""
    return {s.move_count: statistics.mean(t[ticket_index] for t in s.detective_tickets)
            for s in _round_snapshots(record)}


def _aggregate(series_list: list[dict[int, float]]):
    """Average per-game series by move_count; return (moves, means, stds, counts)."""
    by_move: dict[int, list[float]] = defaultdict(list)
    for series in series_list:
        for move, value in series.items():
            by_move[move].append(value)
    moves = sorted(by_move)
    means = [statistics.mean(by_move[m]) for m in moves]
    stds = [statistics.pstdev(by_move[m]) if len(by_move[m]) > 1 else 0.0 for m in moves]
    counts = [len(by_move[m]) for m in moves]
    return moves, means, stds, counts


def survival_curve(records: list[GameRecord], max_move: int = 24):
    """Fraction of games in which Mr. X is still uncaught at each move."""
    n = len(records)
    moves = list(range(max_move + 1))
    return moves, [sum(r.length >= m for r in records) / n for m in moves]


# -- orchestration ------------------------------------------------------------


def analyze(board, mr_x_fn, detective_fn, games: int = 100, seed: int = 0,
            out_dir: str | Path = "analysis") -> tuple[Path, str]:
    """Record ``games`` games and write metric plots + a ``report.md`` to ``out_dir``."""
    rng = random.Random(seed)
    records: list[GameRecord] = []
    for _ in range(games):
        starts = rng.sample(sorted(board.stations), 4)
        records.append(record_game(board, mr_x_fn(rng), detective_fn(rng), starts[0], starts[1:]))

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    mr_x_label = type(mr_x_fn(random.Random(0))).__name__
    detective_label = type(detective_fn(random.Random(0))).__name__
    matchup = f"{mr_x_label} (X)  vs  {detective_label} (D)"
    num_detectives = len(records[0].snapshots[0].detective_pos)
    det_winrate = sum(r.winner == "detectives" for r in records) / games
    lengths = [r.length for r in records]
    avg_sub = f"{matchup}  ·  mean ± std over {games} games (seed {seed})"
    flat_sub = f"{matchup}  ·  {games} games (seed {seed})"

    def line(*series, std=True):
        return [(s[0], s[1], s[2] if std else None, label) for s, label in series]

    near = _aggregate([distance_series(board, r, min) for r in records])
    mean = _aggregate([distance_series(board, r, statistics.mean) for r in records])
    _line_plot(out_dir / "distance_over_time.png", "Detective → Mr. X distance over time", avg_sub,
               "Mr. X move", "graph distance",
               line((near, "nearest detective"), (mean, "mean detective")))

    sv_moves, sv_frac = survival_curve(records)
    _line_plot(out_dir / "survival_curve.png", "Mr. X survival curve", flat_sub,
               "Mr. X move", "fraction of games still uncaught",
               [(sv_moves, sv_frac, None, "P(uncaught)")])

    _hist_plot(out_dir / "game_length_hist.png", "Game length (Mr. X moves survived)", flat_sub,
               "Mr. X moves", "games", lengths)

    belief = _aggregate([belief_size_series(r) for r in records])
    _line_plot(out_dir / "belief_size_over_time.png", "Belief-set size over time", avg_sub,
               "Mr. X move", "possible Mr. X stations", line((belief, "belief size")))

    part = _aggregate([partition_size_series(board, r) for r in records])
    _line_plot(out_dir / "partition_size_over_time.png", "D1 mean partition size over time", avg_sub,
               "Mr. X move", "mean stations per detective", line((part, "cluster size")))

    spread = _aggregate([centroid_spread_series(board, r) for r in records])
    _line_plot(out_dir / "centroid_spread_over_time.png", "D1 centroid spread over time", avg_sub,
               "Mr. X move", "mean distance centroid → cluster", line((spread, "spread")))

    dspread = _aggregate([detective_spread_series(board, r) for r in records])
    _line_plot(out_dir / "detective_spread_over_time.png", "Detective spread over time", avg_sub,
               "Mr. X move", "mean pairwise detective distance", line((dspread, "spread")))

    mob = _aggregate([mr_x_mobility_series(board, r) for r in records])
    _line_plot(out_dir / "mr_x_mobility_over_time.png", "Mr. X mobility over time", avg_sub,
               "Mr. X move", "free neighbouring stations", line((mob, "escape options")))

    taxi = _aggregate([ticket_series(r, 0) for r in records])
    bus = _aggregate([ticket_series(r, 1) for r in records])
    und = _aggregate([ticket_series(r, 2) for r in records])
    _line_plot(out_dir / "ticket_economy_over_time.png", "Detective tickets remaining over time", avg_sub,
               "Mr. X move", "mean tickets per detective",
               line((taxi, "taxi"), (bus, "bus"), (und, "underground")))

    summary = (f"matchup: {matchup}\n"
               f"games: {games} (seed {seed}), detectives: {num_detectives}\n"
               f"detective win-rate: {det_winrate:.1%}  |  Mr. X win-rate: {1 - det_winrate:.1%}\n"
               f"game length (Mr. X moves): mean {statistics.mean(lengths):.1f}, "
               f"median {statistics.median(lengths):.0f}, max {max(lengths)}\n")
    (out_dir / "summary.txt").write_text(summary)
    _write_report(out_dir, matchup, games, seed, num_detectives, det_winrate, lengths)
    return out_dir, summary


_PLOTS = [
    ("distance_over_time.png", "Detective → Mr. X distance over time",
     "How close the pursuers get. Late moves average over fewer (surviving) games."),
    ("survival_curve.png", "Mr. X survival curve",
     "Fraction of games in which Mr. X is still uncaught at each move."),
    ("game_length_hist.png", "Game-length histogram", "Distribution of how long Mr. X survives."),
    ("belief_size_over_time.png", "Belief-set size over time",
     "Detective uncertainty; collapses to ~1 at the reveal moves 3/8/13/18/24."),
    ("partition_size_over_time.png", "D1 partition size", "Mean belief stations assigned per detective."),
    ("centroid_spread_over_time.png", "D1 centroid spread",
     "Mean distance from each detective's centroid to its assigned cluster."),
    ("detective_spread_over_time.png", "Detective spread", "Mean pairwise distance between detectives."),
    ("mr_x_mobility_over_time.png", "Mr. X mobility", "Free neighbouring stations available to Mr. X."),
    ("ticket_economy_over_time.png", "Detective ticket economy", "Mean tickets remaining, per type."),
]


def _write_report(out_dir, matchup, games, seed, num_detectives, det_winrate, lengths) -> None:
    lines = [
        "# Scotland Yard — analysis report",
        "",
        f"- **Matchup:** {matchup}",
        f"- **Games:** {games}  ·  **Seed:** {seed}  ·  **Detectives:** {num_detectives}",
        f"- **Detective win-rate:** {det_winrate:.1%}  ·  **Mr. X win-rate:** {1 - det_winrate:.1%}",
        f"- **Game length (Mr. X moves):** mean {statistics.mean(lengths):.1f}, "
        f"median {statistics.median(lengths):.0f}, max {max(lengths)}",
        "",
        "> Every time-series curve is a **mean over all games** with a ±1 std band. Right-hand tails "
        "average over fewer games (only those still running), so they reflect survivor games.",
        "",
    ]
    for filename, title, caption in _PLOTS:
        lines += [f"## {title}", "", caption, "", f"![{title}]({filename})", ""]
    (out_dir / "report.md").write_text("\n".join(lines))


def _line_plot(path, title, subtitle, xlabel, ylabel, series) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    for xs, ys, stds, label in series:
        ln, = ax.plot(xs, ys, marker="o", markersize=3, label=label)
        if stds is not None:
            ax.fill_between(xs, [y - s for y, s in zip(ys, stds)], [y + s for y, s in zip(ys, stds)],
                            alpha=0.15, color=ln.get_color())
    ax.set_title(f"{title}\n{subtitle}", fontsize=11)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def _hist_plot(path, title, subtitle, xlabel, ylabel, values) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(values, bins=range(0, 26), color="#1f77b4", edgecolor="white")
    ax.set_title(f"{title}\n{subtitle}", fontsize=11)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def main(argv: list[str] | None = None) -> None:
    from .agents.heuristic import HeuristicDetective, HeuristicMrX
    from .agents.random_agent import RandomAgent

    parser = argparse.ArgumentParser(description="Analyse Scotland Yard games and write a report.")
    parser.add_argument("out_dir", help="directory to write plots + report.md into")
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
    print(f"report + plots written to {out}/report.md")


if __name__ == "__main__":
    main()
