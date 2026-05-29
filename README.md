# Scotland Yard AI

A faithful digital implementation of the board game **Scotland Yard**, and a lab for learning and
comparing game-playing AI methods (heuristics → belief-state MCTS → self-play reinforcement learning).

See [`CLAUDE.md`](CLAUDE.md) for the game rules and project concepts, and [`docs/devlog/`](docs/devlog/)
for the development journal.

## Status

- ✅ Map graph imported & verified (199 stations, typed transport edges) — `scotland_yard/board.py`
- ✅ Game engine (rules, tickets, state, observations) — 22 tests, validated by 2000-game smoke run
- ✅ Belief tracker + baseline agent + playable text CLI (`python -m scotland_yard.cli --play detectives`)
- ⬜ AI comparison lab (heuristic / MCTS / RL)

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```
