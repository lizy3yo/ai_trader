# Round 13 plan (written 2026-11-30, before any 2025-26 result for these rules)

Follow-up suggested by round 12's data, tested ONLY on data not yet seen for these rules (like round 8 A).
Round 12 C (implied volatility, longs only) failed BUILD 2021-06 to 2022 (a crypto bear market) but passed CHECK 2023-24.
The two strongest CHECK rules, picked AFTER seeing CHECK (so CHECK no longer counts as evidence):
- C1: DVOL z (previous 60 daily 11:00-UTC values) >= 1.5 -> LONG, hold 7 days.
- C2: VRP = DVOL - 30-day realised vol; VRP rank (previous 60 days) >= 0.90 -> LONG, hold 7 days.
Rules, costs and trade engine exactly as round 12 (`tools/round12.py`; XM 1-hour bars, spread floor, swaps, 12:00 UTC
decision, stop 2.5 x daily ATR(14), $33 = 1R). Nothing re-tuned.

Gate, EXAM 2025-01-01 to 2026-11-30 only, per rule (pooled BTC + ETH), stricter than round 12 because the rules were
picked from 6: average >= +0.10R, per-trade t >= 2, both coins average > 0, >= half the months up. A rule passes only if
it clears all four. Any pass gets the lot-size check at $1,650.
Tool: `tools/round13.py` -> `results/round13/results.txt`.

## Result (2026-11-30, `results/round13/results.txt`): FAILED, 0 pass
- C1 DVOL z >= 1.5: 2025-26 pooled 34 trades -0.02R (t -0.19); BTC -0.01R, ETH -0.03R.
- C2 VRP rank >= 0.90: 54 trades +0.09R (t 0.53), months up 44%; BTC +0.23R, ETH -0.05R.
- Buying crypto fear (implied-vol spikes) worked only in the 2023-24 bull market; it is not a standalone edge.
