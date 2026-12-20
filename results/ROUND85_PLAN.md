# Round 85 plan (written 2026-12-03, before any result): size by how trendy ALL markets are when a trade opens

Round 84's diagnosis: the whole system made $1-2 a day on the choppiest days of 2023-26 and $37-40 on the most trending
days (average 20-day efficiency ratio of the streams' markets). But that split was by the day a trade CLOSED, so it
partly sees the trade's own move (a trending market made the trade win AND raised the ratio). Its per-stream gate (each
stream's own market, at entry) did not help. This round tests the honest version: the MARKET-WIDE trendiness known
when the trade OPENS. Own design, no questions. Same streams and yardstick as round 84 ($33 a trade; days lost =
worst drop / $ a day).

## Signal
At a trade's entry day: the average over gold, US500, US100, Japan 225, BTC and ETH of yesterday's 20-day efficiency
ratio (|20-day move| / sum of daily moves). Five groups, cut points from 2017-22 only.
## Variants (size multiplier by group, choppiest -> most trending)
V1 skip group 1 (0 / 1 / 1 / 1 / 1). V2 skip groups 1-2 (0 / 0 / 1 / 1 / 1). V3 lean (0.5 / 0.5 / 1 / 1 / 1.5).
V4 lean hard (0 / 0.5 / 1 / 1.5 / 2). Chosen on 2017-22: highest $ a day / |worst drop|.
## Works if
Against no change: days lost lower in BOTH 2023-24 and 2025-26, and $ a day at least 80% of no change in both.
Shown first (information): average R per trade by entry-time group in each period.
Then the $1,000 question as round 84 (size for a $300 worst drop in 2017-22; size for $30 a day in 2023-26).
Tool: `tools/round85.py` -> `results/round85/results.txt`. Live bots NOT touched.

## Result (2026-12-03, `results/round85/results.txt`): does not work - trendiness only helps in hindsight
- Average R per trade by market-wide trendiness AT ENTRY (choppiest -> most trending): 2017-22 +0.21 / +0.27 / +0.10
  / +0.20 / +0.15R; 2023-24 +0.15 / -0.00 / +0.24 / +0.20 / +0.26R; 2025-26 +0.25 / +0.11 / +0.27 / +0.15 / +0.02R -
  no steady pattern. Round 84's "trending days earn more" came from the trades' own moves.
- Chosen on 2017-22: V3 lean (half size in the 2 choppiest groups, 1.5x in the most trending): $11.5 / $14.4 / $9.0 a
  day, days lost 84 / 40 / 134 (no change: 69 / 40 / 80) -> does not work. V1, V2, V4 also worse in 2025-26.
- $1,000: still ~$10 a trade for a $300 worst drop -> ~$3-4.5 a day.
Status: FAILED. Live bots NOT changed.
