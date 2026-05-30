"""Graphical rendering of the game state as an abstract node-link graph.

Two output modes, sharing one drawing routine:
- **file** (`render_state`, `render_game`) — PNG frames + an assembled GIF, headless-safe (Agg).
- **live** (`live_game`) — a single window that updates between moves, using whatever interactive
  matplotlib backend is available (Qt/Tk/GTK).

Stations are nodes at their stored coordinates; edges are coloured by transport. An "analysis"
overlay shows the detectives' belief set (where Mr. X *could* be) plus his true position, making the
hidden-information dynamic visible.

Requires the ``viz`` extra (matplotlib); live mode additionally needs an interactive backend.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # safe default for file output / tests; live mode switches backend
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from .board import Transport  # noqa: E402
from .runner import iter_game_states  # noqa: E402
from .state import GameState  # noqa: E402

# (colour, linewidth, linestyle, z-order) per transport.
_EDGE_STYLE = {
    Transport.TAXI: ("#e8c100", 0.5, "solid", 1),
    Transport.BUS: ("#2ca02c", 1.1, "solid", 2),
    Transport.UNDERGROUND: ("#d62728", 1.8, "solid", 3),
    Transport.WATER: ("#1f77b4", 1.3, "dashed", 2),
}
_DETECTIVE_COLORS = ["#0044cc", "#9467bd", "#17becf", "#8c564b", "#e377c2"]


def _belief_to_set(belief) -> set[int]:
    return set(getattr(belief, "possible", belief) or [])


def _draw(ax, state: GameState, belief_set: set[int], show_mr_x: bool, title: str,
          partition: dict[int, list[int]] | None = None) -> None:
    """Draw one game state onto ``ax`` (clears it first). Shared by file and live modes.

    If ``partition`` (detective_index -> belief stations) is given, belief nodes are ringed in their
    owning detective's colour instead of the plain orange belief ring.
    """
    ax.clear()
    board = state.board
    pos = {sid: (s.x, s.y) for sid, s in board.stations.items()}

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

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.scatter(xs, ys, s=14, c="#cfcfcf", edgecolors="#888888", linewidths=0.3, zorder=4)

    # Station id labels, offset just above each node so markers don't cover them.
    for sid, (x, y) in pos.items():
        ax.annotate(str(sid), (x, y), textcoords="offset points", xytext=(0, 4),
                    ha="center", va="bottom", fontsize=6, color="#333333", zorder=6)

    if partition is not None:
        # Tint each detective's allotted belief cluster in that detective's colour.
        for i, stations in partition.items():
            if not stations:
                continue
            color = _DETECTIVE_COLORS[i % len(_DETECTIVE_COLORS)]
            ax.scatter([pos[s][0] for s in stations], [pos[s][1] for s in stations],
                       s=70, facecolors="none", edgecolors=color, linewidths=1.6, zorder=5)
    elif belief_set:
        ax.scatter([pos[s][0] for s in belief_set], [pos[s][1] for s in belief_set],
                   s=70, facecolors="none", edgecolors="#ff7f0e", linewidths=1.4, zorder=5)

    for i, station in enumerate(state.detective_pos):
        x, y = pos[station]
        ax.scatter([x], [y], s=160, c=_DETECTIVE_COLORS[i % len(_DETECTIVE_COLORS)],
                   edgecolors="black", linewidths=0.8, zorder=7)
        ax.annotate(str(i + 1), (x, y), color="white", ha="center", va="center",
                    fontsize=8, fontweight="bold", zorder=8)

    if show_mr_x:
        x, y = pos[state.mr_x_pos]
        ax.scatter([x], [y], s=260, c="black", marker="*", edgecolors="white",
                   linewidths=0.8, zorder=9)

    ax.set_title(title)
    ax.invert_yaxis()  # top-left origin so the layout reads like a map
    ax.axis("off")
    ax.set_aspect("equal")
    ax.legend(handles=_legend(show_mr_x, bool(belief_set)), loc="upper right",
              fontsize=8, framealpha=0.9)


def render_state(
    state: GameState,
    path: str | Path,
    *,
    belief=None,
    show_mr_x: bool = True,
    title: str | None = None,
    partition: dict[int, list[int]] | None = None,
) -> Path:
    """Render one game state to an image file."""
    belief_set = _belief_to_set(belief)
    fig, ax = plt.subplots(figsize=(13, 10))
    _draw(ax, state, belief_set, show_mr_x, title or _default_title(state, belief_set), partition)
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


# -- driving a game for visualisation -----------------------------------------


def _resolve_setup(board, seed, mr_x_agent, detective_agent, mr_x_start, detective_starts):
    import random

    from .agents.random_agent import RandomAgent

    rng = random.Random(seed)
    mr_x_agent = mr_x_agent or RandomAgent(rng)
    detective_agent = detective_agent or RandomAgent(rng)
    if mr_x_start is None or detective_starts is None:
        starts = rng.sample(sorted(board.stations), 4)
        mr_x_start, detective_starts = starts[0], starts[1:]
    return mr_x_agent, detective_agent, mr_x_start, detective_starts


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
    color_partition: bool = False,
) -> Path:
    """Play a game and render a frame per ply into ``out_dir`` (analysis view), optionally a GIF.

    With ``color_partition``, belief nodes are tinted by their owning detective (the D1 partition).
    """
    from .agents.heuristic import partition_belief

    setup = _resolve_setup(board, seed, mr_x_agent, detective_agent, mr_x_start, detective_starts)
    out_dir = Path(out_dir)
    frames: list[Path] = []
    for state, tracker in iter_game_states(board, *setup):
        part = partition_belief(board, state.detective_pos, tracker.possible) if color_partition else None
        frames.append(render_state(state, out_dir / f"frame_{len(frames):03d}.png",
                                   belief=tracker, partition=part))
    if make_gif and frames:
        _write_gif(frames, out_dir / "game.gif")
    return out_dir


class LiveView:
    """A persistent interactive window that redraws on demand. Reusable across game loops."""

    def __init__(self, figsize=(13, 10)):
        self.plt = _interactive_pyplot()
        self.fig, self.ax = self.plt.subplots(figsize=figsize)
        self.plt.ion()
        self.plt.show(block=False)

    def update(self, state: GameState, *, belief=None, show_mr_x: bool = True,
               title: str | None = None, pause: float = 0.001) -> None:
        belief_set = _belief_to_set(belief)
        _draw(self.ax, state, belief_set, show_mr_x, title or _default_title(state, belief_set))
        self.fig.canvas.draw_idle()
        self.plt.pause(pause)  # let the GUI event loop render

    def hold(self) -> None:
        """Block until the user closes the window (call at game end)."""
        self.plt.ioff()
        self.plt.show(block=True)


def live_game(
    board,
    *,
    mr_x_agent=None,
    detective_agent=None,
    mr_x_start: int | None = None,
    detective_starts: list[int] | None = None,
    seed: int = 0,
    delay: float = 0.8,
) -> None:
    """Play a game in a live, self-updating window (analysis view). Blocks until the window closes."""
    setup = _resolve_setup(board, seed, mr_x_agent, detective_agent, mr_x_start, detective_starts)
    view = LiveView()
    for state, tracker in iter_game_states(board, *setup):
        view.update(state, belief=tracker, show_mr_x=True, pause=delay)
    print("Game finished — close the window to exit.")
    view.hold()


def _interactive_pyplot():
    """Switch matplotlib to an available interactive backend and return the pyplot module."""
    for backend in ("QtAgg", "Qt5Agg", "TkAgg", "GTK4Agg", "GTK3Agg", "MacOSX"):
        try:
            plt.switch_backend(backend)
            return plt
        except Exception:
            continue
    raise RuntimeError(
        "No interactive matplotlib backend available for live rendering. Install Tk "
        "(e.g. the 'tk' package) or PyQt, ensure a display is set, or use --render-demo "
        "for file output instead."
    )


def render_paths(board, mr_x_path, detective_paths, path: str | Path,
                 title: str = "Agent paths") -> Path:
    """Draw each agent's trajectory over a faint board: detectives in colour, Mr. X black-dashed."""
    pos = {sid: (s.x, s.y) for sid, s in board.stations.items()}
    fig, ax = plt.subplots(figsize=(13, 10))

    for transport, (color, lw, ls, z) in _EDGE_STYLE.items():
        segs = [[pos[a], pos[b]] for a, by_t in board.adjacency.items()
                for b in by_t.get(transport, ()) if a < b]
        if segs:
            ax.add_collection(LineCollection(segs, colors=color, linewidths=lw * 0.6,
                                             linestyles=ls, zorder=1, alpha=0.15))
    ax.scatter([p[0] for p in pos.values()], [p[1] for p in pos.values()],
               s=8, c="#dddddd", zorder=2)

    for i, route in enumerate(detective_paths):
        color = _DETECTIVE_COLORS[i % len(_DETECTIVE_COLORS)]
        xs, ys = [pos[s][0] for s in route], [pos[s][1] for s in route]
        ax.plot(xs, ys, color=color, lw=2, alpha=0.85, marker="o", markersize=3,
                zorder=4, label=f"Detective {i + 1}")
        ax.scatter([xs[0]], [ys[0]], color=color, marker="s", s=70, edgecolors="black",
                   linewidths=0.6, zorder=5)  # start

    mx = [pos[s][0] for s in mr_x_path]
    my = [pos[s][1] for s in mr_x_path]
    ax.plot(mx, my, color="black", lw=2, ls="--", alpha=0.85, marker="*", markersize=9,
            zorder=6, label="Mr. X")
    ax.scatter([mx[0]], [my[0]], color="black", marker="s", s=70, zorder=7)  # start

    ax.set_title(title)
    ax.invert_yaxis()
    ax.axis("off")
    ax.set_aspect("equal")
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    return path


def render_analysis_game(board, out_dir: str | Path, *, seed: int = 0,
                         mr_x_agent=None, detective_agent=None) -> Path:
    """Play one heuristic game and write partition-coloured frames + GIF + an agent-paths figure."""
    import random

    from .agents.heuristic import HeuristicDetective, HeuristicMrX, partition_belief

    rng = random.Random(seed)
    starts = rng.sample(sorted(board.stations), 4)
    mr_x_agent = mr_x_agent or HeuristicMrX()
    detective_agent = detective_agent or HeuristicDetective()

    out_dir = Path(out_dir)
    frames: list[Path] = []
    mr_x_path: list[int] = []
    detective_paths: list[list[int]] | None = None
    for state, tracker in iter_game_states(board, mr_x_agent, detective_agent, starts[0], starts[1:]):
        part = partition_belief(board, state.detective_pos, tracker.possible)
        frames.append(render_state(state, out_dir / f"frame_{len(frames):03d}.png",
                                   belief=tracker, partition=part))
        # Sample one trajectory point per round (consistent phase) plus the terminal state.
        if state.mr_x_to_move or state.is_terminal:
            mr_x_path.append(state.mr_x_pos)
            if detective_paths is None:
                detective_paths = [[] for _ in state.detective_pos]
            for i, p in enumerate(state.detective_pos):
                detective_paths[i].append(p)

    if frames:
        _write_gif(frames, out_dir / "game.gif")
    render_paths(board, mr_x_path, detective_paths or [], out_dir / "paths.png")
    return out_dir


def _write_gif(frames: list[Path], path: Path) -> None:
    try:
        from PIL import Image
    except ImportError:
        return
    images = [Image.open(f) for f in frames]
    images[0].save(path, save_all=True, append_images=images[1:], duration=700, loop=0)
