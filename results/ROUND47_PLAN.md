# Round 47 plan (written 2026-12-01, before any result): the gold bot's rule on other bar sizes and windows

The live gold bot buys the first 1-hour close above the prior 360 hours' high with the close above EMA(400), stop 3 x
ATR(14), target 5 x ATR(14), long only. Is that a fluke of 1-hour bars and a 360-hour window? Round 46 asked the same
for the crypto bots. Own design, no questions. Market: GOLD (XM minute data, New York clock bars).

## Candidates (5), all long only, entries / exits as the live rule
- Same ~15-day window on other bars: **30-minute** (720-bar high, EMA 800), **2-hour** (180-bar high, EMA 200),
  **4-hour** (90-bar high, EMA 100); ATR(14) of the bars used; stop 3 ATR, target 5 ATR.
- 1-hour bars with **half** (180-hour high) and **double** (720-hour high) the window, EMA(400).
The 1-hour 360 version (the live rule) is shown for reference. 1R = the 3-ATR stop; $ = R x $33; today's XM costs.

## Pass (each candidate) - as round 46 (single market)
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, beats >= 95% of 200 random-timing
   draws (same side, same stop and target as a share of price, random day within +-60 days at the same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Shown: monthly correlation with the live 1-hour rule. Lot-size check for any pass.
Tool: `tools/round47.py` -> `results/round47/results.txt`.

## Result (2026-12-01, `results/round47/results.txt`): 0 of 5 pass - and the live rule itself would not pass this gate
Every version is positive in every period (2025-26: +0.12 to +0.54R, $15-70 a month), but none beats random timing in
2017-22 (6-88%): random long copies make +0.04 to +0.25R because gold rose through most of 2017-26. The live 1-hour
360 rule (research copy on New-York-clock bars, reference): +0.17 / +0.30 / +0.33R ($11 / $24 / $33 a month), 2017-22
t 1.45, beats random 83%. Lesson: most of the gold bot's profit is being long gold with a stop during a long rally,
not the breakout timing - it will earn while gold trends up and should be expected to struggle if gold turns down.
Correlation of the variants with the live rule 0.46-0.94. Status: FAILED (no new gold bot). Live bots NOT changed.
