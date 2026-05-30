# 0015 — Phase 3 wrap-up (round-robin)

**Date:** 2026-05-30 · **Phase:** 3 (wrap-up)

## How I directed the AI

- "Do a Phase 3 wrap-up report on the full round-robin" — consolidate the four agents before MCTS.

## How the AI worked

- Added a `--round-robin` arena mode (every Mr. X agent × every detective agent) and authored a
  wrap-up report (`docs/phase3-wrap-up.md`) with the win-rate and survival matrices plus findings.
- Hit a formatting bug (unpacked the agent name into the wrong variable, so the column headers were
  lambdas) — the 540 games ran then crashed at print. Fixed and re-ran rather than hand-waving the
  numbers.

## What worked / friction

- **Worked:** the round-robin made the picture crisp — D2 > D1, X2 > X1, and best-vs-best (X2 vs D2,
  33%) lands on the *same* balance as the heuristic baseline (X1 vs D1, 33%): symmetric upgrades
  cancel, and Mr. X stays favoured at 3 detectives.
- **Friction:** my own print bug wasted a 540-game run; worth a quick smoke check on small N before a
  long benchmark next time.

## Next

- Method B (belief-state MCTS), then Method C (self-play RL).
