# Round 71 plan (written 2026-12-03, before any result): tailoring the user's gold EMA-fan pattern until it works

The user, after rounds 69-70 failed: "you should create strategy based on that tho / modify it and tailor it to work
properly". So: keep the user's idea (the EMA 8 / 13 / 21 fan opening into a staircase run on gold) and fix what rounds
69-70 showed was wrong, then pick the best versions FAIRLY - chosen on 2017-22 only, then one try on 2023-24 and
2025-26 that cannot be redone. Own design, no questions. GOLD, XM minute data, New-York clock, today's XM costs and swaps.

## What rounds 69-70 showed, and the fix tried for each
1. On 1-minute bars the run after entry is only 2-3 spreads -> slower bars: 5, 15, 30 and 60 minutes.
2. Only ~1 in 8 fan-openings becomes a big run; most are false starts -> two kinds of trigger:
   - FAN: the round 69 fan-opening (close > EMA8 > EMA13 > EMA21, all rising, close > EMA200, not ordered on the 10
     bars before).
   - POWER: FAN plus the signal candle is a strong one like the big candles in the user's charts: body >= 1 ATR14 in
     the trade direction and tick volume >= 1.5 x its 20-bar average.
3. Small fans inside a bigger opposite trend fizzle -> context filter:
   - NONE; HTF: the 4-hour EMA 8 / 13 / 21 are fanned the same way (last completed 4-hour bar); DAILY: last completed
     day's close above (longs) / below (shorts) the 50-day EMA of daily closes.
4. The EMA21 exit gives back much of the run -> three exits:
   - E21: next open after a close through EMA21 (round 69);
   - E8: next open after a close through EMA8 (ride the yellow line, the user's staircase);
   - T2: target 2R, else the E21 exit.
   All with the 2-ATR safety stop and at most 240 bars.
5. Gold rose 2017-26 -> SIDES: both directions, or long only.
Signals only on bars closing 03:00-11:59 New York (London open to New York midday). One position at a time.
Grid: 4 bar sizes x 2 triggers x 3 contexts x 3 exits x 2 sides = 144 versions. 1R = the 2-ATR stop; $ = R x $33.

## Selection - on 2017-22 ONLY (BUILD)
A version qualifies if, in 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 3.0 (raised from 2.0 because 144
versions are tried), >= 4 of 6 years up. The 3 qualifying versions with the highest t are the finalists.
Shown for honesty: how many of the 144 are positive in 2017-22 (with no edge, about half would be by luck).

## Finalists' one try (cannot be redone)
1. 2017-22: beats >= 95% of 200 random-timing draws (same side, stop share, hold time; random day +-60 days, same clock).
2. 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the 2017-22 and 2023-24 averages stay > 0.
3. 2025-26: average > 0 and $/month > 0.
A finalist that passes all three is a candidate demo bot (needs the user's go-ahead), with a lot-size check.
Also shown for all 144 (after selection): share positive in 2023-24 and 2025-26, to see whether the family as a whole
holds up.
Tool: `tools/round71.py` -> `results/round71/results.txt`.

## Result (2026-12-03, `results/round71/results.txt`): no version qualifies - nothing to take to the one-try test
- Only 45 of 144 versions were even positive in 2017-22 (with no edge about half would be by luck), and none reached
  t 3.0. Best: 60-minute POWER (fan opens on a big high-volume candle), no filter, 2R target, both sides: 65 trades in 6
  years, +0.26R, $8 a month at $33 a trade, t 1.84.
- After selection, for honesty: 30 of 144 versions positive in 2023-24, 71 of 144 in 2025-26 - the family as a whole
  does not hold up.
- What helped a little: slower bars and the strong-candle trigger. What did not: the 4-hour / daily trend filters,
  long-only, the exits.
Status: FAILED (0 qualify). Live bots NOT changed.
