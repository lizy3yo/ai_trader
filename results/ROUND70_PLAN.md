# Round 70 plan (written 2026-12-03, before any result of this round): the gold staircase "step" (pause, then next leg)

The user's second chart shows the staircase itself: a run, a pause where price goes sideways along the yellow / green
lines while the fan stays open, then the next run. Round 69 tests entering when the fan first opens. This round tests
entering on the PAUSE inside an already-open fan, i.e. the classic "first pullback to the fast average" in a trend.
Own design, no questions. GOLD, XM minute data, New-York clock, today's XM costs and swaps; EMA 8 / 13 / 21 / 200.

## Rule (long; short = mirror)
- Fan open for at least 10 bars: EMA8 > EMA13 > EMA21 and close > EMA21 on each of the last 10 bars, close > EMA200.
- Pause: a bar's low touches or dips below EMA13 (the green line) while its close stays above EMA21 (the fan holds).
- Entry: buy-stop above that pause bar's high (the next bar must trade above it, i.e. the staircase resumes), valid for
  the next 3 bars only; if not triggered, no trade.
- Stop: below EMA21 at the pause bar minus 0.5 ATR14 (at least 1 ATR from entry). Exit at the next open after a close
  below EMA21, or the stop, or 240 bars. One position at a time. Hours: pause bars 03:00-11:59 New York.
1R = entry - stop; $ = R x $33.

## Candidates (3): STEP on 1-minute, 5-minute and 15-minute bars (long and short pooled).
## Pass (each candidate) - as round 69
1. BUILD 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, beats >= 95% of 200 random-timing
   draws.
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Also shown: the no-cost result, long vs short, run size vs spread.
Tool: `tools/round70.py` -> `results/round70/results.txt`.

## Result (2026-12-03, `results/round70/results.txt`): 0 of 3 pass - buying the pause loses too
| Candidate | 2017-22 | 2023-24 | 2025-26 | No costs (2017-22 / 23-24 / 25-26) |
|---|---|---|---|---|
| STEP 1-minute | 14,415 trades (9 a day), win 19%, -0.33R | -0.31R | -0.21R | -0.08 / -0.09 / -0.05R |
| STEP 5-minute | 3,004 (2 a day), win 24%, -0.15R | -0.13R | -0.11R ($-155/mo) | -0.04 / -0.04 / -0.06R |
| STEP 15-minute | 1,041, win 24%, -0.09R | -0.14R | -0.11R ($-48/mo) | -0.01 / -0.10 / -0.05R |
- In plain words: after a pause to the green line, the "next step up" happens less often than the pattern suggests; it
  loses before costs on every bar size and in every period.
Status: FAILED (0 of 3). Live bots NOT changed.
