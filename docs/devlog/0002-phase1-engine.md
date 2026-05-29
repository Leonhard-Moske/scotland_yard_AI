# 0002 — Phase 1: game engine

**Date:** 2026-05-29 · **Phase:** 1

## How I directed the AI

- A single one-line instruction: save the prompts, then "continue with phase 1." No further spec —
  I let the AI build the engine from the approved plan on its own.

## How the AI worked

- Built the engine modules (`tickets`, `state`, `rules`, `observation`) plus a 22-test suite, then
  validated end-to-end with a 2000-game random-playout smoke test (all games terminate, full 24-move
  survival path exercised).
- Caught and fixed one of its *own* test bugs: a "Mr. X cornered" test assumed he'd be ticketless, but
  the detective's move had handed him a ticket — the engine was right, the test was wrong. Reworked it
  to corner him by occupation instead.

## What worked / friction

- **Worked:** autonomous build from a one-line instruction; the random smoke test is a cheap, strong
  confidence check on turn-flow interactions the unit tests don't fully cover.
- **Friction:** none with the collaboration — the only hiccup was the self-inflicted test bug above,
  surfaced and fixed within the same run.

## Next

- Phase 2: text/CLI to play a game, a belief-state tracker, and a random baseline agent.
