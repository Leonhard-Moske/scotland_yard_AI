# 0003 — Phase 2: CLI, belief tracker, baseline agent

**Date:** 2026-05-29 · **Phase:** 2

## How I directed the AI

- One instruction: "go ahead with phase 2." Again no spec — the AI worked from the plan.

## How the AI worked

- Built the belief-state tracker, the `Agent` interface + `RandomAgent`, a programmatic game runner,
  and an interactive text CLI (`python -m scotland_yard.cli`).
- Backed it with tests, including a strong invariant check (Mr. X's true position is never excluded
  from the belief set) run over 300 random games, plus a piped-input smoke test of the interactive CLI.
- Made one deliberate design call worth noting: the driver hands each agent its legal moves, so
  detectives never receive Mr. X's hidden position — keeping the imperfect-information boundary clean.

## What worked / friction

- **Worked:** the belief invariant test is a high-value, cheap correctness guarantee for the piece
  every future agent depends on. The CLI is genuinely playable now.
- **Friction:** minor self-correction only (an ugly inline import in a test, cleaned up immediately).

## Next

- Phase 3 — the AI comparison lab. First decision point that needs *me*: which method(s) to build
  first and how to scope them. Until now direction has been "follow the plan"; here I'll want to choose.

## Note on the AI roadmap (still open)

Per earlier feedback, no AI method is committed yet. Phase 3 is where we'll actually pick — likely
starting with a belief-driven heuristic agent as the first opponent that can beat random.
