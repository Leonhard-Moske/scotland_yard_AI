# 0012 — Probabilistic belief + D2 lookahead detective

**Date:** 2026-05-30 · **Phase:** 3 (lookahead, part 1 of 2)

## How I directed the AI

- Asked it to lay down the D2/X2 algorithms so we could **finalize the strategies** before coding.
- Steered the design well beyond the original "naive lookahead": make the belief **probabilistic**
  ("analog instead of digital"), make the Mr. X model a **tunable blend** of all candidates rather
  than one assumption, ground X2's detective model in the **belief set**, and make **depth a CLI
  parameter**. Then chose the expected-coverage-distance leaf for D2.

## How the AI worked

- Wrote the algorithms out (entropy formula, the expected-capture-time recursion) and showed they
  *unify*: depth-1 expected-capture-time with a coverage/entropy leaf = the two simpler objectives.
  That collapsed several of my open choices into one design.
- Built it bottom-up: a `WeightedBelief` distribution + tunable transition model, wired through the
  observation/driver, then `LookaheadDetective` (D2).
- **Measured honestly and fixed a real miss:** the first D2 (greedy rollout that made all detectives
  chase one station → they clumped) did *not* beat D1, and got worse with depth. Switching the
  rollout to model the detectives as the actual D1 policy (partition + centroid) fixed it — D2 then
  beat D1 at depth 1 (38% vs 29% vs heuristic Mr. X over 120 games).

## What worked / friction

- **Worked:** finalizing the strategy through the Q&A first, then the AI verifying with the arena
  rather than assuming. The "it didn't help, here's why, fixed" loop on the rollout policy is exactly
  the kind of thing the metrics work was for.
- **Honest result:** depth >1 doesn't monotonically help — an approximate rollout compounds model
  error. Worth remembering when we judge X2 and later methods.

## Next

- **X2** (Mr. X lookahead): belief-based detective models (D1-on-belief + adversarial), survival +
  unpredictability objective, CLI depth — the second half of this step.
