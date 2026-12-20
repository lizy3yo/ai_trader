# Round 65 plan (written 2026-12-01, before any result): bull / bear switch for the crypto second leg

Crypto has long bull and bear phases. The classic switch is the 200-day average of daily closes. Two questions:
(a) do second-leg LONGS do better when the coin is above its 200-day average (bull phase)?
(b) do second-leg SHORTS (weak on their own, round 52 / 57) become worthwhile when the coin is below its 200-day average?
Bear filters on plain Keltner breakdown shorts failed (round 22); a 200-day guard on the gold bot failed (round 50).
Own design, no questions. BTCUSD + ETHUSD, New-York-clock bars; daily close = last minute close of each New York day;
the regime uses the latest COMPLETED day before the signal. Today's XM costs; 1.5 x spread runs.

## Candidates (4)
- LONG-BULL 30m / 2h: keep second-leg longs (round 53 30-minute / round 51 2-hour trades) only when the coin's last daily
  close > its 200-day average. Judged as a FILTER (round 32 gates below).
- SHORT-BEAR 30m / 2h: second-leg shorts (round 57 30-minute / round 52 2-hour trades) only when the last daily close <
  its 200-day average. Judged as a STANDALONE strategy (round 52 gates below).

## Pass
Filters (LONG-BULL), in BOTH 2023-24 and 2025-26: kept average > removed average; beats >= 95% of 1,000 random filters
of the same size; $/month at equal worst drop >= all trades'; step 1 holds at 1.5 x spread. 2017-22: kept >= removed.
Standalone (SHORT-BEAR): 2017-22 >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both coins
positive; 2023-24 average > 0, t >= 1.0; 1.5 x spread 2017-22 and 2023-24 averages > 0; 2025-26 average > 0.
(Random-timing control for the shorts is not re-run: the kept trades are a subset of round 52 / 57 trades.)
Tool: `tools/round65.py` -> `results/round65/results.txt`.

## Result (2026-12-01, `results/round65/results.txt`): 0 of 4 pass - the 200-day switch hurts
| Candidate | 2017-22 | 2023-24 | 2025-26 |
|---|---|---|---|
| 30-minute longs, bull only | kept +0.31R vs bear +0.29R | +0.20R vs -0.11R (beat 93%) | **-0.01R vs bear +0.34R** |
| 2-hour longs, bull only | +0.64R vs +0.40R | +0.30R vs +1.55R | +0.10R vs +0.54R |
| 30-minute shorts, bear only | 307 trades, +0.19R, $26/mo, t 1.79 | -0.09R | -0.09R, -$22/mo |
| 2-hour shorts, bear only | 84, +0.59R, $23/mo, t 1.22 | -0.07R | +0.15R, $9/mo |
- In plain words: the second leg works in both bull and bear phases (in 2025-26 the longs taken BELOW the 200-day average
  did best - sharp rebounds inside a falling market). A bull-only switch would have thrown most of the recent profit
  away. Crypto shorts stay weak even in bear phases.
Status: FAILED (0 of 4). Live bots NOT changed.
