# 0001 — Kickoff & brainstorm

**Date:** 2026-05-29 · **Phase:** 0 → 1

## How I directed the AI

- Opened with one broad prompt: gather info about Scotland Yard and brainstorm the way ahead.
  Deliberately open-ended — I wanted options, not to hand over a fixed spec.
- In the setup question round, I steered the "AI ambition" choice toward *learning and comparing
  several methods* rather than committing to one — and explicitly that nothing about which AI(s)
  is decided yet.
- Added two requirements mid-stream: (1) the devlog should be about *how I work with the AI*, not the
  project details; (2) put the broad concepts into `CLAUDE.md`.

## How the AI worked

- Researched first, then ran a single structured multiple-choice question round to lock the big
  decisions before writing any code.
- Verified the map data with quick shell analysis before hardcoding any numbers into tests.
- Plan-first: wrote a plan, got approval, then built the scaffold.

## What worked / friction

- **Worked:** the up-front question round — efficient, avoided wrong assumptions. Plan-first kept me in control.
- **Friction:** the first devlog draft was too long and stuffed with domain detail (rules, an AI-method
  catalogue) I'd skip — and it documented AI choices we haven't made. We refocused the devlog on the
  interaction itself; this entry is the rewrite.

## Decisions this session (detail lives elsewhere)

- Stack, interface, and map-sourcing → settled; see the plan and `CLAUDE.md`.
- Which AI method(s) and how many → **not decided yet**, on purpose.

## Next

- Build the game engine (Phase 1).
