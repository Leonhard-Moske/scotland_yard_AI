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
- ⬜ AI comparison lab (heuristic / MCTS / RL)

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
