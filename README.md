# Scotland Yard AI

A faithful digital implementation of the board game **Scotland Yard**, and a lab for learning and
comparing game-playing AI methods (heuristics → belief-state MCTS → self-play reinforcement learning).

See [`CLAUDE.md`](CLAUDE.md) for the game rules and project concepts, and [`docs/devlog/`](docs/devlog/)
for the development journal.

## Status

- ✅ Map graph imported & verified (199 stations, typed transport edges) — `scotland_yard/board.py`
- ✅ Game engine (rules, tickets, state, observations) — 22 tests, validated by 2000-game smoke run
- ✅ Belief tracker + baseline agent + playable text CLI (`python -m scotland_yard.cli --play detectives`)
- ✅ Graphical board rendering — abstract node-link graph, PNG frames + GIF (`scotland_yard/render.py`)
- 🚧 AI comparison lab — heuristics (`agents/heuristic.py`) + D2 lookahead detective (`agents/lookahead.py`)
- ⬜ X2 lookahead Mr. X, MCTS, RL

## Playing against the AI / benchmarking

```bash
.venv/bin/python -m scotland_yard.cli --play mrx --opponent heuristic --render   # you vs heuristic detectives
.venv/bin/python -m scotland_yard.arena --games 200                              # benchmark agents head-to-head
```

The heuristic agents (Phase 3, Part 1): detectives partition the belief set by proximity and converge
on each cluster's graph centroid; Mr. X maximizes distance to the nearest detective and reserves
black/double tickets for emergencies. In the arena they take the detective win-rate vs a random Mr. X
from ~16% to ~100%, and heuristic Mr. X escapes random detectives nearly every game.

## Metrics & analysis

```bash
.venv/bin/python -m scotland_yard.metrics out/ --games 200 --matchup heuristic   # aggregate plots
.venv/bin/python -m scotland_yard.cli --render-paths out/ --seed 7                # one game: paths + partition frames
```

`metrics.py` records many games and writes a **`report.md`** embedding the plots with the full
simulation parameters (matchup, games, seed, win-rate, game length). Plots: detective→Mr. X distance,
survival curve, game-length histogram, belief-set size, D1 partition size & centroid spread, detective
spread, Mr. X mobility, and detective ticket economy — each a mean ± std band over all games.
`--render-paths` draws each agent's trajectory and tints belief nodes by their owning detective.

## Graphical output

```bash
.venv/bin/pip install -e ".[viz]"
.venv/bin/python -m scotland_yard.cli --render-demo out/ --seed 7   # frames + game.gif
.venv/bin/python -m scotland_yard.cli --live --seed 7 --delay 0.8   # live updating window
.venv/bin/python -m scotland_yard.cli --play detectives --render    # play, with a live view
```

`--live` opens a self-updating window (needs an interactive matplotlib backend — Qt or Tk — and a
display); `--render-demo` is the headless file-output alternative. Adding `--render` to `--play`
shows a live view alongside the text prompts — from your side's perspective (belief rings when you
hunt as the detectives; Mr. X's true position when you are Mr. X).

Renders an analysis view: transport-coloured edges, numbered detectives, Mr. X's true position
(star), and the detectives' belief set (orange rings) — so you can watch the belief balloon between
reveals and collapse to one node when Mr. X surfaces.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```
