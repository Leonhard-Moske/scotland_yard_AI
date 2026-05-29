# 0005 — Graphical rendering

**Date:** 2026-05-29 · **Phase:** 2 (follow-up)

## How I directed the AI

- Asked for a graphical output of the game state, but loosened the constraints up front: an *abstract
  graph* is fine (not the real London map), and *output-only* (no need to take inputs). Then asked
  the AI which approach it would pick rather than dictating one.

## How the AI worked

- Recommended matplotlib drawing a node-link graph at the stations' stored coordinates, and — before
  committing — checked those coordinates were well-spread enough to use as a layout (they were),
  avoiding a layout-tuning detour.
- Built `render.py`: PNG frame per ply + an assembled GIF, with an "analysis" overlay showing the
  detectives' belief set *and* Mr. X's true position together.

## What worked / friction

- **Worked:** reusing the coordinates we already had made the layout legible for free. The belief
  overlay turned out to be the most informative part — you can watch the belief balloon between
  reveals and collapse to a single node when Mr. X surfaces.
- **Delegating the "which tool" choice** worked well here: low-stakes, and the AI checked its
  assumption (coordinates) before building.

## Next

- Phase 3 decision (which AI method first) still pending.
