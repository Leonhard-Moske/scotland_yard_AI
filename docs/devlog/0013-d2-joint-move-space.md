# 0013 — D2 redesigned around the joint move space

**Date:** 2026-05-30 · **Phase:** 3 (lookahead)

## How I directed the AI

- I wanted to **understand why the detectives clumped**, and stated my mental model plainly: "in my
  head the algorithm works on all detectives simultaneously ... they share their plans, behave as a
  single entity."
- That surfaced a mismatch, and I made the call: drop the belief-split (partition) for this model —
  "the joined move space is the more interesting algorithm."

## How the AI worked

- Separated the two places detectives "move": the **live decision** (which was sequential-greedy —
  each detective optimised alone with the others frozen) and the **rollout** inside the search (where
  the clumping bug actually was — every simulated detective walked toward the single most-likely
  station, so they converged). Explained why each behaved as it did.
- Acknowledged my mental model (joint optimisation) was *not* what it had built, then rewrote D2
  around the **joint move space**: optimise the combination of not-yet-moved detectives together,
  top-K pruned, with division of labour emerging from the coverage objective (no partition).

## What worked / friction

- **Worked:** stating my mental model out loud caught a real, unstated design gap. The honest
  "here are the two move sites, the bug was in this one, and your model differs from what I built"
  was exactly the clarity I wanted.
- **Result:** joint depth-1 beat the sequential version *and* ran faster — 40% vs heuristic Mr. X
  (sequential 38%, D1 29%), captures random Mr. X in ~6 moves, and 7s vs 27s for 120 games (top-K
  pruning beats the old partition rollout over huge early beliefs).
- Deferred: depth >1 with joint branching is expensive; I stopped that exploratory run.

## Next

- **X2** (Mr. X lookahead), then MCTS / RL — carrying the "joint/holistic, probabilistic" preference.
