# ADR 0001 — Import and verify open-source map data

**Date:** 2026-05-29 · **Status:** accepted

## Context

The core data asset is the 199-station board graph with transport-typed edges. Transcribing it by
hand from the physical board is slow and the most error-prone part of the project.

## Decision

Import the open dataset **AlexElvers/scotland-yard-data** (`stations.txt`, `connections.txt`) into
`data/`, and treat a programmatic verification step (`Board.verify()` + `tests/test_board.py`) as the
authoritative check. Verification asserts: 199 stations (ids 1–199), bidirectional edges, and exact
per-type edge counts (346 taxi / 99 bus / 20 underground / 3 water).

## Consequences

- Fast, low-error start; the map is trusted only after it passes verification.
- The source repo has no explicit license; map adjacency is factual game data. We attribute the source
  and keep our verification as the source of truth. If licensing ever matters, we can regenerate the
  data from a board scan without changing any downstream code.
