# 0011 — Analysis report & more metrics

**Date:** 2026-05-30 · **Phase:** 3 (instrumentation)

## How I directed the AI

- Reviewed the plots and gave specific feedback: auto-generate a **Markdown report** embedding them;
  state the **simulation params** (games, win-rate, which models are playing); the belief and centroid
  curves **don't make clear whether they're one run or an average** — fix that; and asked whether there
  are **other metrics worth looking at**.

## How the AI worked

- Fixed the averaging ambiguity directly: every aggregated plot now has a subtitle
  ("Matchup · mean ± std over N games (seed)") and a shaded ±1 std band, with the matchup label derived
  automatically from the agent classes.
- Generated `report.md` embedding all plots with the params, win-rates, game-length stats, and a note
  that late-move points average over fewer (surviving) games.
- Answered "other metrics?" with a curated pick-list rather than guessing; I chose all four and it
  implemented them: survival curve, detective spread, Mr. X mobility, and ticket economy (the last
  needed adding wallet counts to the trace).

## What worked / friction

- **Worked:** the pick-list turned my open question into a concrete decision in one step. The new
  ticket-economy plot is already insightful — detectives drain taxi tickets to ~0 by end-game, which
  forces them onto scarcer bus/underground (the gifting-Mr.-X tension made visible).
- **Takeaway:** "make the plot say what it is" is cheap and high-value — labelling the matchup and the
  averaging removed real ambiguity I'd have kept misreading.

## Next

- The deferred **D2/X2 lookahead** agents, judged against this report as the baseline.
