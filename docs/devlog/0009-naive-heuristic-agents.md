# 0009 — Naive heuristic agents (Phase 3, Part 1)

**Date:** 2026-05-30 · **Phase:** 3

## How I directed the AI

- I asked to **discuss the algorithms before building** — I described my own from-scratch designs for
  both sides (detectives: proximity-partition vs. a lookahead search with an internal Mr. X model;
  Mr. X: distance-maximization vs. lookahead) and said I wanted to talk them through until aligned.
- Answered two rounds of structured questions to lock the design: **heuristics first**; detectives
  head for the **graph centroid** of their assigned belief cluster; Mr. X maximizes **min-distance**
  and uses black/double **emergency-only**; detectives **prefer plentiful tickets**.

## How the AI worked

- Reflected each of my four algorithms back with the concrete mechanics and subtleties (e.g. min- vs
  sum-distance, the centroid "dithering between two blobs" failure mode), and flagged the one piece of
  plumbing they all needed: the driver must hand detectives their belief set, since an agent never
  sees Mr. X move.
- Built it heuristics-first: belief plumbing (`Observation.mr_x_belief`, a shared
  `belief.update_from_transition`, a cached `Board.distance`), the two agents, an `arena.py` benchmark,
  and a `--opponent heuristic` CLI flag. 39 tests pass.

## What worked / friction

- **Worked:** talking the algorithms through *first* paid off — the two question rounds converged the
  design quickly and the implementation went in cleanly. The arena gave instant validation: detective
  win-rate vs random Mr. X went 16% → 100%; heuristic Mr. X escapes random detectives every game;
  heuristic-vs-heuristic is a competitive 29%.
- **My takeaway:** designing the agent on paper (the partition, the distance objective) before asking
  for code made the whole exchange faster and the result match my mental model.

## Next

- The deferred **D2/X2 lookahead** agents (detective belief-flood search; Mr. X minimax), then
  Method B (belief-state MCTS) and Method C (self-play RL).
