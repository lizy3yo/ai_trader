# Gold Trend Rider: my own gold strategy (written 2026-11-28, before any result)

User: "create another strategy for gold itself, like your own strategy on how you would trade it."

## Why this design (from what the XM data has shown)
1. Gold trends over weeks: the 1-hour 360-bar breakout (config.yaml) passes every check; minute-to-hour patterns do not.
2. A breakout buys at the high. Buying a dip inside an established trend should give a better price and a tighter stop.
3. Gold's spread is 9-17% of a 5-15 minute move but ~4% of an hourly move and ~2% of a 4-hour move: enter in liquid
   hours, then hold winners for days so each trade is large compared with the spread.
4. Holding costs money: XM charges longs -$0.79/oz a night (Wednesday x3); the test pays it.

## Rule (1-hour bars, New York time, XM 1-minute data turned into hourly bars)
- Trend switch: LONG regime when close > EMA(400) and close > close 480 bars ago (~20 trading days).
  SHORT regime (tested as a variant) = the mirror.
- Dip: close <= EMA(20) - k x ATR(14), k = 0.5 / 1.0 / 1.5.
- Trigger: "now" = buy at the next bar's open; "turn" = wait (up to 6 bars) for a bar that closes above the previous bar's
  high, then buy at the next open (dip cancelled if the regime switches off first).
- Entries only for signal bars closing between 03:00 and 12:00 NY. One position at a time.
- Initial stop: the lowest low of the last 6 bars - 0.5 ATR, at most 3 ATR from entry (at least 1 ATR).
- Exit: trailing stop = highest close since entry - m x ATR(14) at entry, m = 3 / 5 (never below the initial stop);
  or a close back below EMA(400) (regime off) -> out next open; or 240 bars (~10 days).
- Costs: recorded spread at entry (buy at ask), short exits pay the spread, XM gold swap for every 17:00 NY rollover held.
  R = profit / initial stop distance.

## Choice and gates
Grid: k (3) x trigger (2) x m (2) x side long / long+short (2) = 24. Pick the best per-day luck score on BUILD 2017-22.
G1 BUILD: >= 150 trades, average >= +0.10R, t >= 2.5, >= 4 of 6 years positive.
G2 CHECK 2023-24: average > 0, t >= 1.
G3 EXAM 2025-26 (once): average > 0 with t >= 1.5 and half the months up; still positive with double spread; and the
   rule must beat RANDOM entries inside the same regime with the same stops / exits in every period (otherwise the dip
   timing adds nothing over "be long while gold trends").
Information: trades per month, money on $500 at 2%, and overlap with the existing gold breakout bot.

## Result (2026-11-28, `tools/gold_trend_rider.py` -> `results/gold_trend_rider.txt`): FAILED at G1
All 24 settings lose in BUILD 2017-22 (-0.09R to -0.30R a trade, wins 13-29%, 0-3 of 6 years up). Chosen (dip 0.5 ATR,
"turn" trigger, 5-ATR trail, long only): build -0.106R (t -0.6), check +0.123R, exam +0.646R (t 1.9).
Random entries in the same uptrend with the same exits: build -0.100, check +0.151, exam +0.504: the dip timing adds
nothing; the 2025-26 gains are just being long during gold's big rally. Long + short is worse everywhere.
Lesson: on gold, buying dips inside a trend loses while buying breakouts (the passed 360-hour breakout) works: gold's
dips tend to keep going, its breakouts tend to keep going too. Momentum, not mean reversion, at every horizon tested.

Amendment (2026-11-28, before re-running): the first run charged today's gold swap (-$0.79/oz a night, quoted at ~$4,070 gold)
in every year. The live bot's backtester scales it to the price at the time (config.yaml swap_ref_price 4070), so 2017-19
nights cost ~1/3 as much. Re-run with the same scaling; nothing else changes.

## Corrected run (swap scaled to price; `results/gold_trend_rider.txt`): still FAILED
Chosen (dip 0.5 ATR, turn, 5-ATR trail, long): build +0.077R (t 0.4, 3/6 years), check +0.204R, exam +0.659R (t 1.9).
Random entries in the same regime: build +0.039, check +0.208, exam +0.516 -> the dip timing still adds nothing that random
entries in the uptrend do not get; fails G1 (needs +0.10R and t 2.5) and the random-entry test.
