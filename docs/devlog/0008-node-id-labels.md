# 0008 — Node id labels

**Date:** 2026-05-29 · **Phase:** 2 (follow-up)

## How I directed the AI

- One-line request: the nodes have to show the id. (Called out as "the last feature.")

## How the AI worked

- Added id labels to the shared `_draw` routine (so they appear in file, live, and in-play views),
  offset just above each node so detective/Mr. X markers don't cover them.
- Checked legibility properly rather than trusting the downscaled thumbnail: rendered a frame,
  cropped a quadrant at native resolution, and bumped the font from 4.5→6pt / darker grey once it
  confirmed the labels were small.

## What worked / friction

- **Worked:** putting the labels in the single shared draw routine meant one change covered every
  render mode. Verifying on a cropped native-res crop (not the thumbnail) caught that the first size
  was too small.

## Next

- Visualisation is feature-complete for now. Phase 3 (which AI method first) is the open decision.
