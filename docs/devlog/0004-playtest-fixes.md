# 0004 — Playtest fixes (move counter, visible transport)

**Date:** 2026-05-29 · **Phase:** 2 (follow-up)

## How I directed the AI

- I **played the detective side myself** and reported two things that felt wrong: the move counter
  jumping 0→2→4, and Mr. X's transport mode not being shown.

## How the AI worked

- Investigated with a trace *before* changing code. Findings:
  - The counter was **not** a bug — the engine faithfully counts Mr. X's 24 travel boxes. The real
    cause was the random baseline picking a double move 92% of the time (110 double combinations vs
    10 singles on turn 1), burning both double cards instantly. Fixed the *agent* to use doubles
    sparingly, not the counter.
  - The hidden transport mode **was** a real CLI bug — the rules make the mode public; only the
    destination is hidden. The observation layer already had it right; the CLI was over-hiding.
  - While digging, the AI also found a latent bug: a reveal landing on the first leg of a double
    move wasn't announced. Fixed and added a regression test.

## What worked / friction

- **Worked:** hands-on playtesting surfaced issues the unit tests missed, and the AI root-caused with
  a trace instead of guessing — which is what separated the real bug from the not-a-bug.
- **Takeaway for my workflow:** play the thing early; "this feels wrong" reports are cheap and find
  real problems fast.

## Next

- Phase 3 decision (which AI method first) still pending.
