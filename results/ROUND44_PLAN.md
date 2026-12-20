# Round 44 plan (written 2026-12-01, before any result): crypto breakout after the Friday options expiry

Most crypto options (Deribit) expire every Friday at 08:00 UTC, the biggest on the last Friday of the month. Option
hedging is said to hold price in a range before expiry and release it afterwards. Not tested here before (CME gaps and
weekend gaps were). Own design, no questions. Markets: BTCUSD, ETHUSD (XM minute data).

## Rule
- At Friday 08:00 UTC: range = high / low of the 24 hours before (Thursday 08:00 -> Friday 08:00 UTC).
- From then until Sunday 08:00 UTC: buy stop above the range high, sell stop below the range low (first fill cancels
  the other; skip if both in the same minute); stop = the other side of the range (one spread beyond); target = 2 x the
  range from the fill; else exit at Sunday 08:00 UTC. Skip if the range is under 3 spreads.
- **WEEKLY**: every Friday. **MONTHLY**: only the last Friday of each month.
- 1R = the distance to the stop; $ = R x $33; today's XM costs, swaps, stop wins ties. 2 candidates.

## Pass (each candidate)
1. BUILD 2017-22: >= 50 trades (monthly) / 100 (weekly), average >= +0.05R, monthly t >= 2.0, >= 4 of 6 years up, both
   coins positive, beats >= 95% of 200 random-timing draws (same side, same stop and target in ATR, same end time offset,
   random day within +-60 days at the same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round44.py` -> `results/round44/results.txt`.

## Result (2026-12-01, `results/round44/results.txt`): 0 of 2 pass
No expiry effect: WEEKLY +0.01 / +0.02 / -0.03R a trade ($2 / $4 / -$6 a month), MONTHLY +0.04 / -0.17 / -0.07R; neither
beats random timing (86-88%). Status: FAILED. No bot written, live bots NOT changed.
