"""Play Scotland Yard in the terminal against a baseline AI.

    python -m scotland_yard.cli --play detectives                   # you hunt Mr. X (belief hints)
    python -m scotland_yard.cli --play mrx --opponent heuristic      # you flee the heuristic detectives
    python -m scotland_yard.cli --demo                              # watch random-vs-random

Opponent is the random baseline by default; pass --opponent heuristic for the Phase 3 heuristic AI.
"""

from __future__ import annotations

import argparse
import random

from .agents.heuristic import HeuristicDetective, HeuristicMrX
from .agents.lookahead import LookaheadDetective, LookaheadMrX
from .agents.random_agent import RandomAgent
from .belief import BeliefTracker, update_from_transition
from .board import load_board
from .observation import observe
from .rules import apply_move, legal_moves
from .state import DoubleMove, GameState, new_game
from .tickets import Ticket


def _ticket_summary(wallet) -> str:
    return " ".join(f"{t.value[:3]}={wallet[t]}" for t in Ticket if wallet[t] or t != Ticket.BLACK)


def render(state: GameState, human_role: str, tracker: BeliefTracker | None) -> None:
    print("\n" + "=" * 60)
    print(f"Move {state.mr_x_move_count}/24   (reveals after 3, 8, 13, 18, 24)")
    for i, (pos, wallet) in enumerate(zip(state.detective_pos, state.detective_wallets), start=1):
        print(f"  Detective {i}: station {pos:>3}   [{_ticket_summary(wallet)}]")

    if human_role == "mr_x":
        print(f"  Mr. X (you): station {state.mr_x_pos}   "
              f"[{_ticket_summary(state.mr_x_wallet)} double={state.double_moves}]")
    else:
        last = f"last seen at {state.last_revealed}" if state.last_revealed else "never seen"
        line = f"  Mr. X: hidden ({last})"
        if tracker is not None:
            line += f"  — belief: {len(tracker)} possible station(s)"
        print(line)
        if tracker is not None and len(tracker) <= 20:
            print(f"      could be at: {sorted(tracker.possible)}")
    print("=" * 60)


def _choose_human_move(state: GameState, moves):
    who = "Mr. X" if state.mr_x_to_move else f"Detective {state.current_player}"
    print(f"\n{who} to move. Legal moves:")
    for idx, m in enumerate(moves):
        print(f"  [{idx:>2}] {m}")
    while True:
        raw = input("Choose move # (or 'q' to quit): ").strip()
        if raw.lower() == "q":
            raise KeyboardInterrupt
        if raw.isdigit() and 0 <= int(raw) < len(moves):
            return moves[int(raw)]
        print("  invalid choice, try again.")


def _describe_mr_x_move(move) -> str:
    """What detectives publicly learn about a Mr. X move: the mode(s), never the destination."""
    if isinstance(move, DoubleMove):
        return f"double move ({move.first.ticket.value} then {move.second.ticket.value})"
    return f"{move.ticket.value} ticket"


def play(human_role: str, num_detectives: int, seed: int | None,
         show_graphics: bool = False, opponent: str = "random", depth: int = 1) -> None:
    rng = random.Random(seed)
    board = load_board()
    starts = rng.sample(sorted(board.stations), num_detectives + 1)
    state = new_game(board, starts[0], starts[1:])
    tracker = BeliefTracker(board, state.detective_pos)

    human_is_mr_x = human_role == "mr_x"
    ai_role = "detective" if human_is_mr_x else "mr_x"
    if opponent == "heuristic":
        ai = HeuristicDetective() if ai_role == "detective" else HeuristicMrX()
    elif opponent == "lookahead":
        ai = LookaheadDetective(depth=depth) if ai_role == "detective" else LookaheadMrX(depth=depth)
    else:
        ai = RandomAgent(rng)
    ai.reset(ai_role, board,
             observe(state, ai_role, tracker.possible if ai_role == "detective" else None))

    print(f"\nYou are playing as: {human_role}. Opponent: {opponent} AI.")

    view = None
    if show_graphics:
        try:
            from .render import LiveView

            view = LiveView()
        except Exception as exc:  # no interactive backend / display
            print(f"(graphical view unavailable: {exc})")

    def refresh_graphics() -> None:
        if view is not None:
            # Detective view shows the belief and hides Mr. X; Mr. X view shows his true position.
            view.update(state, belief=None if human_is_mr_x else tracker, show_mr_x=human_is_mr_x)

    try:
        while not state.is_terminal:
            render(state, "mr_x" if human_is_mr_x else "detectives", tracker)
            refresh_graphics()
            moves = legal_moves(state)
            human_turn = state.mr_x_to_move == human_is_mr_x
            if human_turn:
                move = _choose_human_move(state, moves)
            else:
                obs_ai = (observe(state, "detective", tracker.possible)
                          if ai_role == "detective" else observe(state, "mr_x"))
                move = ai.choose(obs_ai, moves)
                if state.mr_x_to_move:
                    # Detectives see the transport mode used, not the destination.
                    print(f"\nAI (Mr. X) plays: {_describe_mr_x_move(move)} (destination hidden)")
                else:
                    print(f"\nAI (Detective {state.current_player}) plays: {move}")
            after = apply_move(state, move)
            update_from_transition(tracker, state, after)
            for box in sorted(set(after.revealed) - set(state.revealed)):
                print(f"\n*** Mr. X surfaces at station {after.revealed[box]} (move {box})! ***")
            state = after
    except KeyboardInterrupt:
        print("\nGame aborted.")
        return

    render(state, "mr_x" if human_is_mr_x else "detectives", tracker)
    refresh_graphics()
    won = (state.winner == "mr_x") == human_is_mr_x
    print(f"\nGame over — {state.winner} win. You {'WIN' if won else 'lose'}.")
    if view is not None:
        print("Close the window to exit.")
        view.hold()


def demo(num_detectives: int, seed: int | None) -> None:
    from .runner import play_game

    rng = random.Random(seed)
    board = load_board()
    starts = rng.sample(sorted(board.stations), num_detectives + 1)
    result = play_game(board, RandomAgent(rng), RandomAgent(rng), starts[0], starts[1:])
    print(f"Random vs random: {result.winner} win after {result.mr_x_moves} Mr. X moves.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Play Scotland Yard in the terminal.")
    parser.add_argument("--play", choices=["mrx", "detectives"], help="which side you play")
    parser.add_argument("--demo", action="store_true", help="watch a random-vs-random game")
    parser.add_argument("--render-demo", metavar="DIR",
                        help="render a random game to image frames + a GIF in DIR (needs the viz extra)")
    parser.add_argument("--render-paths", metavar="DIR",
                        help="render one heuristic game: agent paths + partition-coloured frames in DIR")
    parser.add_argument("--live", action="store_true",
                        help="watch a random game in a live updating window (needs an interactive backend)")
    parser.add_argument("--render", action="store_true",
                        help="with --play: also show a live graphical view of the game state")
    parser.add_argument("--opponent", choices=["random", "heuristic", "lookahead"], default="random",
                        help="with --play: which AI to play against (default random)")
    parser.add_argument("--depth", type=int, default=1, help="lookahead depth for --opponent lookahead")
    parser.add_argument("--delay", type=float, default=0.8,
                        help="seconds between frames in --live (default 0.8)")
    parser.add_argument("--detectives", type=int, default=3, help="number of detectives (default 3)")
    parser.add_argument("--seed", type=int, default=None, help="RNG seed")
    args = parser.parse_args(argv)

    if args.render_demo:
        from .render import render_game

        out = render_game(load_board(), args.render_demo, seed=args.seed or 0)
        print(f"Rendered game frames + GIF to: {out}/")
    elif args.render_paths:
        from .render import render_analysis_game

        out = render_analysis_game(load_board(), args.render_paths, seed=args.seed or 0)
        print(f"Rendered agent paths + partition frames to: {out}/")
    elif args.live:
        from .render import live_game

        live_game(load_board(), seed=args.seed or 0, delay=args.delay)
    elif args.demo:
        demo(args.detectives, args.seed)
    elif args.play:
        play("mr_x" if args.play == "mrx" else "detectives", args.detectives, args.seed,
             show_graphics=args.render, opponent=args.opponent, depth=args.depth)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
