# 0006 — Live rendering

**Date:** 2026-05-29 · **Phase:** 2 (follow-up)

## How I directed the AI

- One-line request: add a live rendering option to the existing graphical output.

## How the AI worked

- Refactored the drawing into one shared routine so the new live window and the existing file/GIF
  output can't drift apart, then added `live_game` (switches to an interactive backend, updates a
  single figure between moves) and a `--live` CLI flag.
- Verified what it could headlessly: file rendering unchanged (61 frames + GIF), backend selection
  picks the available `TkAgg` (Qt absent), and flagged clearly that the actual blocking window can't
  be auto-tested from a headless shell — that part is for me to try.

## What worked / friction

- **Worked:** sharing the draw routine kept the change small and avoided duplicate rendering logic.
  The AI was upfront about the limit of its own testing rather than claiming the window "works."
- **Note:** my machine has Tk but not Qt, so live mode runs via TkAgg.

## Next

- Phase 3 decision (which AI method first) still pending.
