# Round 80 plan (written 2026-12-03, before any result of this round): the two gold clues from round 79 - real or luck?

Round 79 (why gold's big moves don't pay) found that a pullback that starts a big move looks like the fizzles at the
moment of entry. Two things still looked better than the rest. Both were already seen on 2023-24 / 2025-26 in round
79, so those numbers cannot count as a fresh test; this round only applies the tests round 79 did NOT run. Own
design, no questions. GOLD 30-minute bars, today's XM costs, $ = R x $33. 0.01 lot gold = 1 ounce.

## Candidate A: the 30-minute entry-time model (round 79 section F)
Signals: wave 3 ATR, pullback 23.6-50%, 2-bar turn, longs and shorts, any hour (no signals 16:00-18:59 New York), no
ribbon filter; stop 0.25 ATR beyond the pullback low; exit SWING (stop raised under each new pullback low); one
position at a time per side. Model: gradient-boosted trees (200 rounds, rate 0.05, 15 leaves, >= 200 signals per
leaf, seed 79) on the 12 entry-time measures, trained on 2017-22 signals only, label = +3R reached before the first
stop. Trade a signal if its score is in the top 20% of 2017-22 scores.
Passes if ALL hold:
1. 2023-26 together (47 months): $ a month > 0 with monthly t >= 1.5.
2. Random timing: its 2023-26 trades beat >= 90% of 200 random-timing draws (same side, stop as a share of price,
   same hold, random day +-60 days, same clock time).
3. 1.5 x spread: 2023-24 and 2025-26 both > 0.
4. Nearby settings, each retrained on 2017-22 (10): top 10% / 30%; label +2R / +4R; 7 / 31 leaves; >= 100 / 400
   signals per leaf; rate 0.1; seed 7. At least 7 of 10 positive in BOTH 2023-24 and 2025-26.
5. Walk-forward: retrained on 2017-24 (top-20% cut from 2017-24 scores), 2025-26 > 0.
Also shown: the simple filter "4-hour fan agrees" on the same signals (does the model beat a plain filter?).

## Candidate B: 30-minute ribbon pullback with a wider stop and a 2R target (round 79 section D)
Wave 3 ATR, pullback 23.6-50%, 2-bar turn, longs and shorts, ribbon EMA 8 > 13 > 21 > 34 > 55 (mirror for shorts),
signals 03:00-11:59 New York, stop 0.5 ATR beyond the pullback low (at least 0.5 ATR from entry), target 2 x risk,
time cap 240 bars, one position at a time per side.
Passes if ALL hold:
1. 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up.
2. Random timing 2017-22: beats >= 95% of 200 draws (same side, stop and target as shares of price, same hold cap).
3. 2023-24 average > 0 with monthly t >= 1.0; 2025-26 average > 0 and $ a month > 0.
4. 1.5 x spread: all three periods > 0.
5. Nearby settings (11): stop 0.375 / 0.75 ATR; target 1.5R / 2.5R / 3R; wave 2 / 4 ATR; pullback 14.6-38.2% /
   38.2-61.8%; turn 1 / 3 bars. Robust if >= 8 of 11 have 2017-22 average > 0 with t >= 2.0, 2023-24 > 0 and
   2025-26 > 0.
A passing candidate gets a lot check and is offered (in words only) as a demo bot; live bots are not changed.
Tool: `tools/round80.py` -> `results/round80/results.txt`.

## Result (2026-12-03, `results/round80/results.txt`): A PASSES its checks (with caveats), B fails
**A. 30-minute entry-time model** - 2017-22 $125 a month (fitted there, so it means nothing), 2023-24 **$24** (66
trades, +0.27R), 2025-26 **$64** (79 trades, +0.56R) a month at $33 risk.
1. 2023-26 together: 145 trades, +0.43R, t 1.93, $44 a month - yes. 2. Beats random timing 96% - yes.
3. 1.5 x spread $22 / $63 - yes. 4. Nearby settings 10 of 10 positive in both periods - yes (but 3 of the 10 are
identical to the rule: 7 / 31 leaves and seed 7 do not change this small model; 7 of 7 distinct). 5. Retrained on
2017-24, 2025-26 = $73 a month - yes.
Caveats (information shown after the verdict):
- Round 79 had already seen its 2023-24 / 2025-26 numbers, so this is a robustness check, not a fresh exam.
- Win 34%, median trade -1R; the best 3 trades (+20.5R, +12.2R, +8.6R) are 67% of the 2023-26 profit - without them
  $15 a month. That is how catching big moves looks: many small losses, a few huge wins.
- Buys +$37 a month, sells +$7 (2023-26). Up in every year 2017-2026 ($236-920 a year since 2023). Worst drop -$301,
  longest losing run 8 trades. Median hold 16 hours - a swing trade (overnight swaps included), not a day trade.
- What it picks: pullbacks when gold is already moving that way on the bigger picture (4-hour fan agrees, above /
  below the 50-day average, up / down on the day), with the ribbon spread wide, the 30-minute range expanding and
  volume above normal.
- The plain "4-hour fan agrees" filter on the same signals made $51 / $39 / $139 a month (2017-22 t only 1.37) - more
  money recently than the model, so the model's edge over a simple trend filter is not proven.
- Lot check: 2025-26 median stop $19 an ounce -> $33 risk = 0.017 lot (0.01-0.02 lot); the widest stop was $73 an
  ounce, so on some trades even 0.01 lot risks more than $33.
**B. 30-minute ribbon pullback, wider stop, 2R** - $23 / $12 / $34 a month; beats random 100%, holds 1.5 x spread,
but 2023-24 t 0.71 (needed 1.0) and only 5 of 11 nearby settings robust -> FAIL.
Status: A = candidate for a demo forward test (needs the user's go-ahead; a model bot would be new code); B failed.
Live bots NOT changed.
