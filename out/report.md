# Scotland Yard — analysis report

- **Matchup:** HeuristicMrX (X)  vs  HeuristicDetective (D)
- **Games:** 200  ·  **Seed:** 0  ·  **Detectives:** 3
- **Detective win-rate:** 29.5%  ·  **Mr. X win-rate:** 70.5%
- **Game length (Mr. X moves):** mean 19.5, median 24, max 24

> Every time-series curve is a **mean over all games** with a ±1 std band. Right-hand tails average over fewer games (only those still running), so they reflect survivor games.

## Detective → Mr. X distance over time

How close the pursuers get. Late moves average over fewer (surviving) games.

![Detective → Mr. X distance over time](distance_over_time.png)

## Mr. X survival curve

Fraction of games in which Mr. X is still uncaught at each move.

![Mr. X survival curve](survival_curve.png)

## Game-length histogram

Distribution of how long Mr. X survives.

![Game-length histogram](game_length_hist.png)

## Belief-set size over time

Detective uncertainty; collapses to ~1 at the reveal moves 3/8/13/18/24.

![Belief-set size over time](belief_size_over_time.png)

## D1 partition size

Mean belief stations assigned per detective.

![D1 partition size](partition_size_over_time.png)

## D1 centroid spread

Mean distance from each detective's centroid to its assigned cluster.

![D1 centroid spread](centroid_spread_over_time.png)

## Detective spread

Mean pairwise distance between detectives.

![Detective spread](detective_spread_over_time.png)

## Mr. X mobility

Free neighbouring stations available to Mr. X.

![Mr. X mobility](mr_x_mobility_over_time.png)

## Detective ticket economy

Mean tickets remaining, per type.

![Detective ticket economy](ticket_economy_over_time.png)
