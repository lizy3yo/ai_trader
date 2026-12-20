# Round 64 plan (written 2026-12-01, before any result): one crypto second-leg bot spread over four bar sizes

The crypto second leg passes on 30-minute, 1-hour, 2-hour and 4-hour bars (rounds 26, 51, 53), with monthly correlation
between bar sizes of only about 0.5-0.75 for 30-minute vs the slower ones. Spreading the same total risk over the four
versions might give the same money with smaller swings (a multi-lookback ensemble of the plain Keltner rule failed in
round 9, but the second leg is a different, stronger signal). Own design, no questions. Trades: round 53 (30m, 1h) and
round 51 (2h, 4h) second legs, BTC + ETH, today's XM costs and the 1.5 x spread runs.

## Candidate (1): ENSEMBLE - each of the 4 versions trades at a quarter of the risk ($8.25 a trade, total $33).
Compared with each single version at the full $33 a trade.

## Pass, in BOTH 2023-24 and 2025-26
1. ENSEMBLE $/month at equal worst drop (its $/month x the single version's drop / its drop) >= the best single
   version's $/month (the strongest competitor in that period).
2. ENSEMBLE monthly Sharpe (mean / standard deviation of monthly $) >= every single version's.
3. Step 1 also holds at 1.5 x today's spread.
2017-22 shown for reference.
Tool: `tools/round64.py` -> `results/round64/results.txt`.

## Result (2026-12-01, `results/round64/results.txt`): fail
| Period | ENSEMBLE ($8.25 x 4) | 30m alone ($33) | 1h | 2h | 4h |
|---|---|---|---|---|---|
| 2017-22 | $82/mo, drop -$141, Sharpe 0.54 | $108, -$393, 0.46 | $85, -$445, 0.49 | $71, -$183, 0.39 | $64, -$123, 0.37 |
| 2023-24 | $55/mo, drop -$293, Sharpe 0.39 | $53, -$533, 0.32 | $45, -$337, 0.31 | $63, -$252, 0.34 | $58, -$134, 0.40 |
| 2025-26 | $36/mo, drop -$469, Sharpe 0.20 | $61, -$871, 0.22 | $40, -$540, 0.16 | $29, -$416, 0.18 | $14, -$264, 0.16 |
- Spreading the risk smooths 2017-22 a lot, but in 2023-24 the 4-hour version alone was smoother, and in 2025-26 the
  30-minute version alone had the better Sharpe. The bar sizes still move together when it matters.
Status: FAILED. Live bots NOT changed.
