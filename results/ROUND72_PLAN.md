# Round 72 plan (written 2026-12-03, before any result): the user's fan with a POWER candle on slower gold bars

Round 71 (selection on 2017-22 only) found no qualifying version, but its best 2017-22 versions all shared two things:
60-minute bars and the POWER trigger (the fan opens on a big, high-volume candle - like the big candles in the user's
charts). Following that lead using 2017-22 information only: same pattern on 1-, 2- and 4-hour bars, with a stronger
power-candle option. Own design, no questions. GOLD, XM minute data, New-York clock, today's XM costs and swaps.

## Changes from round 71
- Bar sizes 60, 120, 240 minutes. Signals at any hour except bars closing 16:00-18:59 New York (daily close / rollover,
  widest spreads) - on slow bars the London-NY window alone leaves too few signals.
- Triggers: POWER (fan opens; candle body >= 1 ATR14 in the trade direction; tick volume >= 1.5 x 20-bar average) and
  POWER2 (body >= 1.5 ATR, volume >= 2 x average).
- Context: NONE or DAILY (as round 71). Exits: E8, E21, T2 (as round 71, 2-ATR safety stop, at most 240 bars).
  Sides: BOTH or LONG.
Grid: 3 x 2 x 2 x 3 x 2 = 72 versions. 1R = the 2-ATR stop; $ = R x $33.

## Selection - on 2017-22 ONLY
Qualifies if in 2017-22: >= 50 trades (slow bars trade less), average >= +0.10R, monthly t >= 3.0, >= 4 of 6 years up.
Top 3 by t are the finalists; shown: how many of 72 are positive in 2017-22.
## Finalists' one try - as round 71
Beats >= 95% of random-timing draws (2017-22); 2023-24 average > 0 and t >= 1.0; 1.5 x spread 2017-22 and 2023-24 > 0;
2025-26 average > 0 and $/month > 0.
Tool: `tools/round72.py` -> `results/round72/results.txt`.

## Result (2026-12-03, `results/round72/results.txt`): no version qualifies
- 40 of 72 positive in 2017-22, none reached t 3.0; the best is again 60-minute POWER (78 trades in 6 years, +0.20R,
  $7 a month, t 1.66). 2- and 4-hour bars were worse, not better.
- After selection: 26 of 72 positive in 2023-24, 24 of 72 in 2025-26 - the family loses on unseen years.
- Conclusion for rounds 69-72 (223 versions): on XM gold the EMA-fan staircase cannot be tailored into a strategy that
  beats costs; the strong-candle version is the closest (a few dollars a month, not provable).
Status: FAILED (0 qualify). Live bots NOT changed.
