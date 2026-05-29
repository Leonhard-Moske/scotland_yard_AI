# 0001 — Kickoff & brainstorm

**Date:** 2026-05-29
**Phase:** 0 (scaffolding) → starting Phase 1 (engine)

## What we did

- **Framed the project.** Build an AI that can play Scotland Yard against a human. Strategy: first a
  *faithful* engine (map + rules), then use it as a lab to learn and compare several AI methods.
- **Researched the game rules** (199 stations; taxi/bus/underground + ferry; ticket economy; Mr. X
  hidden, revealed after moves 3/8/13/18/24; 24 rounds; win/lose conditions). Captured in `CLAUDE.md`.
- **Researched the AI landscape.** Key realization: Scotland Yard is an **imperfect-information**
  game, so plain AlphaZero-style self-play doesn't apply directly. Prior art: belief-state MCTS,
  adversarial Q-learning, and DeepMind's *Player of Games* (built for hidden-info games incl. this one).
  The unifying idea is a reusable **belief-state tracker**.
- **Decided the approach** (with the user): Python · CLI/text first · import+verify the open-source
  map dataset rather than hand-transcribe · AI roadmap should be explicitly *educational/comparative*.
- **Scaffolded the project:** `pyproject.toml`, venv, package layout, `CLAUDE.md`, this devlog system.
- **Imported & verified the map.** Pulled `stations.txt`/`connections.txt` from
  AlexElvers/scotland-yard-data into `data/`. Wrote `scotland_yard/board.py` (graph load + a `verify()`
  that asserts the standard board's structure) and `tests/test_board.py`.

## What worked / what didn't

- **Worked:** the open dataset is clean and matches known board facts exactly. Verification asserts
  199 stations (ids 1–199), edge symmetry, and per-type edge counts — **346 taxi, 99 bus, 20
  underground, 3 water**. Stations break down as 137 taxi-only, 48 taxi+bus, 14 with underground.
  The ferry route is the expected 108–115–157–194 path. **All 8 tests pass.**
- **Note:** the source repo has no explicit license; map adjacency is factual game data — we attribute
  the source and treat our verification script as the source of truth.
- **Didn't hit any dead ends** this session. `uv` isn't installed locally, so we used a plain `venv`.

## Collaboration / AI workflow

- Started from a single open-ended prompt ("gather info about the game and brainstorm the way ahead").
  The AI ran web research, then used a **structured multiple-choice question round** to lock the four
  big decisions (stack, interface, AI ambition, map sourcing) before writing anything — this kept the
  plan grounded in actual intent rather than assumptions.
- On the AI-ambition question I steered it toward *learning multiple methods and comparing them*
  rather than committing to one — the plan was reshaped into a comparison lab as a result.
- I added two requirements mid-stream: (1) the devlog must especially capture **how I drive the AI
  agents** so I can show/improve my workflow at the end; (2) put the broad concepts + devlog
  description into `CLAUDE.md`. Both are now baked in.
- **What worked:** plan-first workflow with an explicit question round; the AI verifying data with
  quick shell analysis (`awk`/`sort`/`uniq`) before hardcoding any "facts" into tests.

## Open questions / next steps

- **Next:** Phase 1 engine — `tickets.py`, `state.py`, `rules.py`, `observation.py`, with tests for
  ticket conservation, reveal turns (3/8/13/18/24), double-move, black/ferry, and win/lose detection.
- Later (Phase 3): pick RL algorithm (DQN vs PPO) and belief-state feature encoding; standardize a
  detective count for training (rules allow up to 5; fewer = faster sims).
