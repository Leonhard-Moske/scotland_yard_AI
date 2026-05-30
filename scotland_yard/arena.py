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


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Benchmark Scotland Yard agents.")
    parser.add_argument("--games", type=int, default=200, help="games per matchup (default 200)")
    parser.add_argument("--seed", type=int, default=0, help="RNG seed (default 0)")
    parser.add_argument("--depth", type=int, default=1, help="lookahead depth for D2 (default 1)")
    args = parser.parse_args(argv)

    board = load_board()
    print(f"\n{args.games} games per matchup (3 detectives, random starts, seed {args.seed})\n")
    print(f"  {'matchup':<32} {'detective win%':>14} {'mean Mr.X moves':>17}")
    print("  " + "-" * 65)
    for label, mr_x_fn, detective_fn in default_matchups(args.depth):
        r = play_series(board, label, mr_x_fn, detective_fn, games=args.games, seed=args.seed)
        print(f"  {r.label:<32} {r.detective_win_rate:>13.1%} {r.mean_mr_x_moves:>17.1f}")
    print()


if __name__ == "__main__":
    main()
