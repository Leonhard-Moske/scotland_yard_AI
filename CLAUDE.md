# Scotland Yard AI

Building an AI that can play the board game **Scotland Yard** against a human, and using the
project as a hands-on lab to learn and compare several AI methods.

## The game (faithful target)

Asymmetric hidden-movement game on a map of London with **199 stations**.

- **Roles:** one **Mr. X** (the hider, position hidden) vs **up to 5 detectives** (visible, cooperate to catch him).
- **Transport / edges:** `taxi` (short), `bus` (medium), `underground` (long), and `water`/ferry
  (Mr. X only, via black ticket). Each move consumes a ticket of the matching type.
- **Tickets:** each detective starts with **11 taxi, 8 bus, 4 underground**. A used detective ticket
  is **handed to Mr. X**. Mr. X starts with **4 taxi, 3 bus, 3 underground, 2 double-move, and
  black tickets = number of detectives** (black hides the transport mode and enables ferries).
- **Hidden info:** Mr. X's station is hidden, **revealed only after moves 3, 8, 13, 18, 24**. His used
  transport mode is always shown.
- **End:** 24 rounds. **Detectives win** by landing on Mr. X (or if he has no legal move).
  **Mr. X wins** by surviving to round 24 or if all detectives get stuck/run out of tickets.

## Why it's interesting for AI

Scotland Yard is an **imperfect-information** game, so naive AlphaZero-style self-play doesn't apply
directly. The unifying, reusable concept is the **belief state**: the set/distribution of stations
Mr. X could be in, consistent with all observations (reveals + the stream of transport tickets used).
Every smart agent builds on the belief tracker.

## Architecture & roadmap

Pure-Python core, CLI/text interface first. See `docs/` and the approved plan for detail.

- **Phase 1 — Engine:** `scotland_yard/board.py` (graph load + verification), `state.py`, `rules.py`,
  `tickets.py`, `observation.py`. Map data lives in `data/` (imported & verified, sourced from
  AlexElvers/scotland-yard-data).
- **Phase 2 — Play + baselines:** `cli.py`, `belief.py`, `agents/random_agent.py`.
- **Phase 3 — AI comparison lab:** `agents/heuristic.py` (Method A), `agents/mcts.py` (belief-state /
  determinized MCTS, Method B), `agents/rl/` (self-play RL, Method C). `arena.py` runs tournaments and
  collects metrics (win rate, capture round, belief-set size).
- **Phase 4 — Iterate & scale.**

A common `Agent` interface (`agents/base.py`) lets every method plug into the same engine and arena.

## Devlog — how we document the journey

`docs/devlog/` is a **chronological journal** of the project. Add a dated entry per work session.
`docs/devlog/README.md` is the index. Bigger choices also get a short ADR in `docs/decisions/`.

Every entry should cover:
- **What we did** — the concrete work this session, and where it fits the roadmap.
- **What worked / what didn't** — results, dead ends, surprises, hypotheses.
- **Collaboration / AI workflow** — *especially important:* how the human directed the AI agents
  (Claude) — prompting approaches, what direction worked, how the workflow evolved. This is a
  first-class deliverable: at the end we want to show and improve the human-AI workflow itself.
- **Open questions / next steps.**

When brainstorming happens, log that it happened and the outcome.

## Dev environment

- Python 3 in a local venv (`.venv/`). Run tests with `.venv/bin/pytest`.
- No external services required for the engine; ML deps (PyTorch/Gymnasium) are added only when Phase 3 RL begins.
