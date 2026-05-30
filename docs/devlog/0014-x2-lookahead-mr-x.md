# 0014 — X2 lookahead Mr. X

**Date:** 2026-05-30 · **Phase:** 3 (lookahead, part 2 of 2)

## How I directed the AI

- "We can go ahead with X2." Also flagged two observations on the D2 result: that the speedup wasn't
  what I'd assumed, and surprise that D2 wasn't far ahead of D1 — both of which I wanted understood,
  not papered over.

## How the AI worked

- Corrected my read of the speedup (it was top-K pruning + dropping the O(belief²) partition rollout,
  not "lookahead once vs three times") and gave an honest account of why depth-1 D2 ≈ D1.
- Built X2: search over Mr. X's moves, detectives modelled on the belief, leaf = survival + entropy,
  depth from CLI, X1 emergency specials kept on top. A test caught that it burned a double whenever a
  detective was adjacent; tightened the cornered rule to match X1.
- **Measured, found it worse, diagnosed, fixed:** the first X2 (belief-greedy detective model) was a
  *worse* evader than the plain X1 (caught ~51% vs 33%). Root cause: a wrong opponent model — a good
  search against a bad model loses to a robust heuristic. Switching to the worst-case *adversarial*
  model (and depth ≥ 2, plus a little entropy) made X2 beat X1 (caught ~27% vs 33%).

## What worked / friction

- **Worked:** the arena turned a plausible-looking agent into a measured failure, then into a fix.
  This is the second time the "build → measure → it's worse → why → fix" loop paid off (D2 rollout,
  then X2 model).
- **Lesson logged:** for search agents in this game, the opponent model matters more than depth; a
  wrong model is actively harmful. Default X2 = adversarial model.

## Next

- Phase 3 wrap-up / comparison, then Method B (belief-state MCTS) and Method C (self-play RL).
