"""Graphical rendering of the game state as an abstract node-link graph.

Output-only (no interaction). Stations are drawn as nodes at their stored coordinates; edges are
coloured by transport. The renderer can overlay an "analysis" view: the detectives' belief set
(where Mr. X *could* be) plus his true position, which makes the hidden-information dynamic visible.

Requires the ``viz`` extra (matplotlib). Uses the non-interactive Agg backend, so it only writes
image files and never opens a window.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from .board import Transport  # noqa: E402
from .state import GameState  # noqa: E402

# (colour, linewidth, linestyle, z-order) per transport.
_EDGE_STYLE = {
    Transport.TAXI: ("#e8c100", 0.5, "solid", 1),
    Transport.BUS: ("#2ca02c", 1.1, "solid", 2),
    Transport.UNDERGROUND: ("#d62728", 1.8, "solid", 3),
    Transport.WATER: ("#1f77b4", 1.3, "dashed", 2),
}
_DETECTIVE_COLORS = ["#0044cc", "#9467bd", "#17becf", "#8c564b", "#e377c2"]


def render_state(
    state: GameState,
    path: str | Path,
    *,
    belief=None,
    show_mr_x: bool = True,
    title: str | None = None,
) -> Path:
    """Render one game state to an image file.

    ``belief``: an iterable of possible Mr. X stations (or a ``BeliefTracker``) to highlight.
    ``show_mr_x``: draw Mr. X's true position (god/analysis view). Set False for a pure detective view.
    """
    board = state.board
    pos = {sid: (s.x, s.y) for sid, s in board.stations.items()}

    fig, ax = plt.subplots(figsize=(13, 10))

    # Edges, one LineCollection per transport (undirected: draw each once with a < b).
    for transport, (color, lw, ls, z) in _EDGE_STYLE.items():
        segs = [
            [pos[a], pos[b]]
            for a, by_t in board.adjacency.items()
            for b in by_t.get(transport, ())
            if a < b
        ]
        if segs:
            ax.add_collection(
                LineCollection(segs, colors=color, linewidths=lw, linestyles=ls, zorder=z, alpha=0.55)
            )

    # Base nodes.
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.scatter(xs, ys, s=14, c="#cfcfcf", edgecolors="#888888", linewidths=0.3, zorder=4)

    # Belief highlight: where the detectives think Mr. X could be.
    belief_set = set(getattr(belief, "possible", belief) or [])
    if belief_set:
        bx = [pos[s][0] for s in belief_set]
        by = [pos[s][1] for s in belief_set]
        ax.scatter(bx, by, s=70, facecolors="none", edgecolors="#ff7f0e", linewidths=1.4, zorder=5)

    # Detectives.
    for i, station in enumerate(state.detective_pos):
        x, y = pos[station]
        color = _DETECTIVE_COLORS[i % len(_DETECTIVE_COLORS)]
        ax.scatter([x], [y], s=160, c=color, edgecolors="black", linewidths=0.8, zorder=7)
        ax.annotate(str(i + 1), (x, y), color="white", ha="center", va="center",
                    fontsize=8, fontweight="bold", zorder=8)

    # Mr. X true position.
    if show_mr_x:
        x, y = pos[state.mr_x_pos]
        ax.scatter([x], [y], s=260, c="black", marker="*", edgecolors="white",
                   linewidths=0.8, zorder=9)

    ax.set_title(title or _default_title(state, belief_set))
    ax.invert_yaxis()  # match a top-left origin so the layout reads like a map
    ax.axis("off")
    ax.set_aspect("equal")
    ax.legend(handles=_legend(show_mr_x, bool(belief_set)), loc="upper right",
              fontsize=8, framealpha=0.9)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return path


def _default_title(state: GameState, belief_set: set[int]) -> str:
    parts = [f"Move {state.mr_x_move_count}/24"]
    parts.append(f"Mr. X last seen: {state.last_revealed}" if state.last_revealed else "Mr. X never seen")
    if belief_set:
        parts.append(f"belief: {len(belief_set)} possible")
    if state.winner:
        parts.append(f"WINNER: {state.winner}")
    return "   |   ".join(parts)


def _legend(show_mr_x: bool, show_belief: bool) -> list[Line2D]:
    handles = [
        Line2D([0], [0], color=c, lw=2, label=t.value)
        for t, (c, *_rest) in _EDGE_STYLE.items()
    ]
    handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor="#0044cc",
                          markersize=9, label="detective"))
    if show_belief:
        handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor="none",
                              markeredgecolor="#ff7f0e", markersize=10, label="Mr. X belief"))
    if show_mr_x:
        handles.append(Line2D([0], [0], marker="*", color="w", markerfacecolor="black",
                              markersize=13, label="Mr. X (true)"))
    return handles


def render_game(
    board,
    out_dir: str | Path,
    *,
    mr_x_agent=None,
    detective_agent=None,
    mr_x_start: int | None = None,
    detective_starts: list[int] | None = None,
    seed: int = 0,
    make_gif: bool = True,
) -> Path:
    """Play a game and render a frame per ply into ``out_dir`` (analysis view), optionally a GIF.

    Defaults to a random-vs-random game with random start positions. Returns the output directory.
    """
    import random

    from .agents.random_agent import RandomAgent
    from .belief import BeliefTracker
    from .rules import apply_move, legal_moves
    from .state import new_game

    rng = random.Random(seed)
    mr_x_agent = mr_x_agent or RandomAgent(rng)
    detective_agent = detective_agent or RandomAgent(rng)
    if mr_x_start is None or detective_starts is None:
        starts = rng.sample(sorted(board.stations), 4)
        mr_x_start, detective_starts = starts[0], starts[1:]

    state = new_game(board, mr_x_start, detective_starts)
    tracker = BeliefTracker(board, state.detective_pos)
    out_dir = Path(out_dir)
    frames: list[Path] = []

    def snapshot() -> None:
        frames.append(render_state(state, out_dir / f"frame_{len(frames):03d}.png", belief=tracker))

    snapshot()
    while not state.is_terminal:
        role = "mr_x" if state.mr_x_to_move else "detective"
        from .observation import observe

        move = (mr_x_agent if state.mr_x_to_move else detective_agent).choose(
            observe(state, role), legal_moves(state)
        )
        before, state = state, apply_move(state, move)
        if before.mr_x_to_move:
            for idx in range(len(before.travel_log), len(state.travel_log)):
                ticket, _p = state.travel_log[idx]
                tracker.mr_x_moved(ticket, before.detective_pos, state.revealed.get(idx + 1))
        else:
            tracker.detectives_moved(state.detective_pos)
        snapshot()

    if make_gif and frames:
        _write_gif(frames, out_dir / "game.gif")
    return out_dir


def _write_gif(frames: list[Path], path: Path) -> None:
    try:
        from PIL import Image
    except ImportError:
        return
    images = [Image.open(f) for f in frames]
    images[0].save(path, save_all=True, append_images=images[1:], duration=700, loop=0)
