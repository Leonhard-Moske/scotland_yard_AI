"""Benchmark agents head-to-head over many games.

    python -m scotland_yard.arena --games 200

Reports, per matchup, the detective win-rate and the mean number of moves Mr. X survived. Agents are
supplied as factories ``fn(rng) -> Agent`` so each game gets a fresh agent.
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass

from .agents.heuristic import HeuristicDetective, HeuristicMrX
from .agents.lookahead import LookaheadDetective, LookaheadMrX
from .agents.random_agent import RandomAgent
from .board import Board, load_board
from .runner import play_game


@dataclass
class SeriesResult:
    label: str
    games: int
    detective_wins: int
    mean_mr_x_moves: float

    @property
    def detective_win_rate(self) -> float:
        return self.detective_wins / self.games


def play_series(board: Board, label: str, mr_x_fn, detective_fn, games: int = 200,
                seed: int = 0, num_detectives: int = 3) -> SeriesResult:
    rng = random.Random(seed)
    det_wins = 0
    total_moves = 0
    for _ in range(games):
        starts = rng.sample(sorted(board.stations), num_detectives + 1)
        result = play_game(board, mr_x_fn(rng), detective_fn(rng), starts[0], starts[1:])
        det_wins += result.winner == "detectives"
        total_moves += result.mr_x_moves
    return SeriesResult(label, games, det_wins, total_moves / games)


def default_matchups(depth: int = 1):
    """(label, mr_x factory, detective factory) for the standard random/heuristic/lookahead comparison."""
    return [
        ("random    X  vs  random    D", lambda rng: RandomAgent(rng), lambda rng: RandomAgent(rng)),
        ("random    X  vs  HEURISTIC D", lambda rng: RandomAgent(rng), lambda _r: HeuristicDetective()),
        ("HEURISTIC X  vs  HEURISTIC D", lambda _r: HeuristicMrX(), lambda _r: HeuristicDetective()),
        (f"HEURISTIC X  vs  LOOKAHEAD D(d{depth})", lambda _r: HeuristicMrX(),
         lambda _r: LookaheadDetective(depth=depth)),
        (f"LOOKAHEAD X(d{depth})  vs  HEURISTIC D", lambda _r: LookaheadMrX(depth=depth),
         lambda _r: HeuristicDetective()),
        (f"LOOKAHEAD X(d{depth})  vs  LOOKAHEAD D(d{depth})", lambda _r: LookaheadMrX(depth=depth),
         lambda _r: LookaheadDetective(depth=depth)),
    ]


# Round-robin roster: every Mr. X agent against every detective agent.
ROUND_ROBIN_MR_X = [
    ("Random", lambda rng: RandomAgent(rng)),
    ("Heuristic (X1)", lambda _r: HeuristicMrX()),
    ("Lookahead (X2,d2)", lambda _r: LookaheadMrX(depth=2)),
]
ROUND_ROBIN_DET = [
    ("Random", lambda rng: RandomAgent(rng)),
    ("Heuristic (D1)", lambda _r: HeuristicDetective()),
    ("Lookahead (D2,d1)", lambda _r: LookaheadDetective(depth=1)),
]


def round_robin(board, games: int = 60, seed: int = 0):
    """Run every Mr. X agent against every detective agent; return {(x_name, d_name): SeriesResult}."""
    results = {}
    for x_name, x_fn in ROUND_ROBIN_MR_X:
        for d_name, d_fn in ROUND_ROBIN_DET:
            results[(x_name, d_name)] = play_series(board, f"{x_name} vs {d_name}",
                                                    x_fn, d_fn, games=games, seed=seed)
    return results


def _print_matrix(results, title, value_fn, fmt):
    det_names = [name for name, _ in ROUND_ROBIN_DET]
    print(f"\n{title}  (rows = Mr. X, cols = detectives)")
    print("  " + " " * 22 + "".join(f"{d:>20}" for d in det_names))
    for x_name, _ in ROUND_ROBIN_MR_X:
        row = "".join(f"{value_fn(results[(x_name, d)]):>20{fmt}}" for d in det_names)
        print(f"  {x_name:<22}{row}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Benchmark Scotland Yard agents.")
    parser.add_argument("--games", type=int, default=200, help="games per matchup (default 200)")
    parser.add_argument("--seed", type=int, default=0, help="RNG seed (default 0)")
    parser.add_argument("--depth", type=int, default=1, help="lookahead depth for D2 (default 1)")
    parser.add_argument("--round-robin", action="store_true",
                        help="run the full agent round-robin and print win-rate + survival matrices")
    args = parser.parse_args(argv)

    board = load_board()

    if args.round_robin:
        print(f"\nRound-robin: {args.games} games/matchup (3 detectives, random starts, seed {args.seed})")
        results = round_robin(board, games=args.games, seed=args.seed)
        _print_matrix(results, "Detective win-rate", lambda r: r.detective_win_rate, ".1%")
        _print_matrix(results, "Mean Mr. X moves survived", lambda r: r.mean_mr_x_moves, ".1f")
        print()
        return
    print(f"\n{args.games} games per matchup (3 detectives, random starts, seed {args.seed})\n")
    print(f"  {'matchup':<32} {'detective win%':>14} {'mean Mr.X moves':>17}")
    print("  " + "-" * 65)
    for label, mr_x_fn, detective_fn in default_matchups(args.depth):
        r = play_series(board, label, mr_x_fn, detective_fn, games=args.games, seed=args.seed)
        print(f"  {r.label:<32} {r.detective_win_rate:>13.1%} {r.mean_mr_x_moves:>17.1f}")
    print()


if __name__ == "__main__":
    main()
