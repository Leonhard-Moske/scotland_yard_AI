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
- **Phase 3 — AI comparison lab:** heuristics **done** (`agents/heuristic.py`, Method A:
  centroid-seeking detectives + min-distance Mr. X); **D2 lookahead detective done**
  (`agents/lookahead.py`: depth-limited expected-capture-time search over a probabilistic belief,
  optimising the detectives **jointly** over the combined move space — no belief partition).
  **X2 lookahead Mr. X done** (same file: search over his moves, detectives modelled adversarially,
  leaf = survival + belief-entropy, X1 emergency specials on top). Next: `agents/mcts.py` (Method B)
  and `agents/rl/` (Method C).
  Lesson: for these search agents the *opponent model* matters more than depth — a wrong model
  (e.g. X2's belief-greedy detectives) is actively harmful; the worst-case adversarial model is robust.
  `arena.py` benchmarks matchups (detective win-rate, mean Mr. X moves survived). `metrics.py`
  records game traces and writes analysis plots (distance-to-Mr.X, game length, belief size, D1
  partition size/spread); `render.py` also draws agent paths and partition-coloured belief nodes.
- **Phase 4 — Iterate & scale.**

A common `Agent` interface (`agents/base.py`) lets every method plug into the same engine and arena.
**Belief plumbing:** the game driver (`runner.py`/CLI/render) maintains the belief and hands it to
agents via the observation — a detective agent never sees Mr. X move, so it can't track belief itself.
Two trackers are kept in lockstep (`belief.update_from_transition` is the shared update step): the
set `BeliefTracker` (`Observation.mr_x_belief`, used by D1 + metrics) and the probabilistic
`WeightedBelief` (`Observation.mr_x_belief_dist`, used by the lookahead agents) whose transition is a
tunable blend of uniform and flight-weighted softmax. `Board.distance` gives cached hop-distances.

## Devlog — record of working with the AI

`docs/devlog/` is a **chronological record of the human–AI interaction process**, not a record of
the project's domain content. Its purpose is to understand and improve how the human works with AI
agents. Add a dated entry per work session; `docs/devlog/README.md` is the index.

The verbatim user prompts for each session are saved under `docs/devlog/prompts/`, one file per
session keyed to the entry number (e.g. `prompts/0001-kickoff-and-brainstorm.md`), kept exactly as
written so they can be reviewed later.

Keep entries **short and focused on the collaboration**. Each entry covers:
- **How I directed the AI** — the prompts and steering: what was asked, how, what was deliberately
  left open vs. specified.
- **How the AI worked** — its process this session (research, question rounds, plan-first, etc.).
- **What worked / friction** — what made the collaboration smooth or needed correcting.
- **Next.**

Rules:
- **Do not restate domain content** (game rules, AI-method descriptions, architecture). That lives in
  this file, the plan, and `docs/decisions/`. The devlog *points* to it instead.
- **Don't pre-document undecided things.** Record a choice only once it's actually made — a one-line
  pointer ("settled, see plan") is enough. Things still open stay out until decided.

Bigger decisions get a short ADR in `docs/decisions/`.

## Dev environment

- Python 3 in a local venv (`.venv/`). Run tests with `.venv/bin/pytest`.
- No external services required for the engine; ML deps (PyTorch/Gymnasium) are added only when Phase 3 RL begins.
