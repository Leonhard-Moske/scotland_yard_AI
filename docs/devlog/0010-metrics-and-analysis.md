# 0010 — Metrics & analysis

**Date:** 2026-05-30 · **Phase:** 3 (instrumentation)

## How I directed the AI

- Before building more agents, I asked to **think of metrics to quantify what's happening across the
  large dataset of games**, and listed specific ones: detective→Mr. X distance; for D1 the belief
  partition size and how displaced each detective's centroid is from its cluster; agent paths on the
  board; a game-length histogram; and the allotted belief rendered on the graph in detective colours.

## How the AI worked

- Proposed the metric set back to me (adding belief-set-size-over-time as the canonical Scotland Yard
  uncertainty curve), then built `metrics.py` (record games → aggregate by move → plots) and extended
  `render.py` with agent-path trajectories and partition-coloured belief nodes.
- Refactored the partition/centroid logic out of the agent into shared functions so the metrics
  measure *exactly* what the agent does, not a re-implementation.
- Verified by eyeballing the plots rather than assuming: the belief/partition curves show the
  reveal-turn sawtooth (collapse at 3/8/13/18/24), and the distance curve dips then rises late
  (survivorship — long games are the ones where Mr. X kept his distance).

## What worked / friction

- **Worked:** the plots immediately validated behaviour and even cross-checked the belief tracker.
  Listing the metrics I wanted up front made this a clean, single-pass build.
- **Reuse paid off:** the earlier shared `iter_game_states` and the extracted partition functions
  meant metrics and rendering both plugged into existing code.

## Next

- Use these metrics as the baseline for the deferred **D2/X2 lookahead** agents, then MCTS / RL.
