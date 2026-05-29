# 0007 — Graphical view while playing

**Date:** 2026-05-29 · **Phase:** 2 (follow-up)

## How I directed the AI

- One-line request: while playing myself, I also want to see the game state (graphically).

## How the AI worked

- Extracted a reusable `LiveView` (persistent window + incremental redraw) and refactored the
  existing `live_game` to use it, then wired it into the interactive play loop behind a `--render`
  flag.
- Got the perspective right without being asked: detective play shows the belief rings and hides
  Mr. X; Mr. X play shows his true position. Falls back to text-only with a warning if no display.

## What worked / friction

- **Worked:** the earlier refactor (one shared `_draw` routine) paid off — adding the in-play view
  was a small change reusing tested code. Text-only play and all 32 tests are unaffected.
- **Honest limit again:** the AI couldn't auto-test the window+input loop headlessly, so it verified
  the shared rendering path and left the live check to me.

## Next

- Phase 3 decision (which AI method first) still pending.
