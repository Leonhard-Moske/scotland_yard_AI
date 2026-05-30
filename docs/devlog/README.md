# Devlog

A chronological journal of the Scotland Yard AI project. One entry per work session.

Every entry covers: **What we did** · **What worked / what didn't** · **Collaboration / AI workflow**
(how the human directed the AI agents — a first-class deliverable) · **Open questions / next steps**.

Verbatim user prompts per session live in [`prompts/`](prompts/). Larger decisions also get a short
ADR in [`../decisions/`](../decisions/).

## Entries

- [0001 — Kickoff & brainstorm](0001-kickoff-and-brainstorm.md) — 2026-05-29 — research, plan, project scaffold, verified map.
- [0002 — Phase 1: game engine](0002-phase1-engine.md) — 2026-05-29 — tickets, state, rules, observations + 22 tests.
- [0003 — Phase 2: CLI, belief, baseline](0003-phase2-cli-belief-baseline.md) — 2026-05-29 — belief tracker, RandomAgent, runner, playable CLI.
- [0004 — Playtest fixes](0004-playtest-fixes.md) — 2026-05-29 — move-counter explanation, visible Mr. X transport, reveal-on-double-leg fix.
- [0005 — Graphical rendering](0005-graphical-render.md) — 2026-05-29 — abstract node-link board render (matplotlib), belief overlay, GIF.
- [0006 — Live rendering](0006-live-rendering.md) — 2026-05-29 — live self-updating window (--live), shared draw routine.
- [0007 — Graphical view while playing](0007-graphics-while-playing.md) — 2026-05-29 — LiveView reused in interactive play (--play --render).
- [0008 — Node id labels](0008-node-id-labels.md) — 2026-05-29 — station ids drawn on every node.
- [0009 — Naive heuristic agents](0009-naive-heuristic-agents.md) — 2026-05-30 — Phase 3 heuristics (D1/X1), belief plumbing, arena.
- [0010 — Metrics & analysis](0010-metrics-and-analysis.md) — 2026-05-30 — game metrics + plots, agent paths, belief partition colouring.
- [0011 — Analysis report & more metrics](0011-analysis-report.md) — 2026-05-30 — auto report.md, mean±std labelling, survival/spread/mobility/ticket metrics.
- [0012 — Probabilistic belief + D2](0012-probabilistic-belief-d2.md) — 2026-05-30 — weighted belief + tunable model, expected-capture-time lookahead detective.
- [0013 — D2 joint move space](0013-d2-joint-move-space.md) — 2026-05-30 — understanding the clumping; redesign D2 to optimise detectives jointly.
- [0014 — X2 lookahead Mr. X](0014-x2-lookahead-mr-x.md) — 2026-05-30 — Mr. X search; "wrong opponent model" made it worse than X1; adversarial model + depth fixed it.
- [0015 — Phase 3 wrap-up](0015-phase3-wrap-up.md) — 2026-05-30 — full round-robin report ([docs/phase3-wrap-up.md](../phase3-wrap-up.md)).
