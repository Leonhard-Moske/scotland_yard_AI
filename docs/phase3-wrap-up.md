# Phase 3 wrap-up — agent round-robin

**Date:** 2026-05-30. Reproduce with `python -m scotland_yard.arena --round-robin --games 60 --seed 0`.

**Setup:** 60 games per matchup, seed 0, 3 detectives, random start positions. Agents:
- **Mr. X:** Random · Heuristic (X1, max-min-distance + emergency specials) · Lookahead (X2, search
  with adversarial detective model, depth 2, survival + entropy).
- **Detectives:** Random · Heuristic (D1, belief partition → centroid) · Lookahead (D2, joint
  expected-capture-time search, depth 1).

## Detective win-rate (rows = Mr. X, cols = detectives)

| Mr. X ＼ Detectives | Random | Heuristic (D1) | Lookahead (D2) |
|---|---|---|---|
| **Random**         | 18.3% | 100.0% | 100.0% |
| **Heuristic (X1)** |  0.0% |  33.3% |  40.0% |
| **Lookahead (X2)** |  0.0% |  28.3% |  33.3% |

*(lower along a row = better evader; higher down a column = better detective)*

## Mean Mr. X moves survived

| Mr. X ＼ Detectives | Random | Heuristic (D1) | Lookahead (D2) |
|---|---|---|---|
| **Random**         | 19.3 | 7.6 | 6.6 |
| **Heuristic (X1)** | 21.0 | 19.1 | 18.7 |
| **Lookahead (X2)** | 21.0 | 19.4 | 18.8 |

## Findings

1. **Real agents crush random.** Any real detective catches random Mr. X ~100% (in ~7 moves); any
   real Mr. X escapes random detectives 100%. The baselines are firmly beaten on both sides.
2. **Detective ladder: D2 > D1.** The joint lookahead catches more than the partition heuristic
   against both Mr. X agents (vs X1: 40% vs 33%; vs X2: 33% vs 28%). Corroborated by a larger run
   (120 games: D2 38% vs D1 29% against X1).
3. **Mr. X ladder: X2 > X1.** The adversarial-model lookahead evades better than the distance
   heuristic against both detective agents (vs D1: caught 28% vs 33%; vs D2: 33% vs 40%).
4. **Upgrading both sides ≈ cancels.** Best-vs-best (X2 vs D2) lands at **33.3%** — the same balance
   as the heuristic-vs-heuristic baseline (X1 vs D1, 33.3%). Each side's lookahead helped against the
   *old* opponent, but against each other the equilibrium barely moved.
5. **Mr. X is favoured at 3 detectives.** Detectives win ≤ 40% in every real matchup — a hidden
   evader who keeps his options open is hard to corner with only three pursuers. This is the
   structural ceiling we kept running into, not a weakness of a particular agent.

## Lessons banked (see devlog 0012–0014)

- **Probabilistic belief** (distribution, not just a set) + a tunable transition model underpins both
  lookahead agents.
- **D2 — joint move space, no partition:** division of labour emerges from the coverage objective;
  an earlier rollout that herded detectives onto one node hurt and got worse with depth.
- **X2 — opponent model matters more than depth:** a plausible belief-greedy detective model made
  Mr. X a *worse* evader than the simple X1; the worst-case adversarial model (+ depth) fixed it.
  "Good search, wrong model" loses to a robust heuristic.

## Caveats

- 60 games/matchup ⇒ ~±6 pp noise on a 30% rate; treat single-cell gaps cautiously (trends
  corroborated by larger runs).
- Depths chosen for tractability (D2 d1 — joint branching makes deeper expensive; X2 d2). Naive
  ticket handling; 3 detectives.

## Next

- **Method B — belief-state MCTS**, then **Method C — self-play RL.**
- Levers worth revisiting for the detectives' ceiling: more detectives (4–5), deeper D2 search, the
  entropy leaf, and a better X2 detective model.
