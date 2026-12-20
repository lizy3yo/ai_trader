# Round 95 plan (written 2026-12-06, before any result of this round): the user's chart - sell the pullback retest

The user sent a GOLD 1-minute chart (4 Dec 2026, about 03:38-04:20 server time) with three fast EMAs (yellow, green,
dark red = EMA 8 / 13 / 21 as in round 69) and a slow black line, in a downtrend: price pulls back into the EMAs,
then drops again. "why cant we get these type of things where we buy the pullback retest ... have you look into it?"
Rounds 69-90 tested pullbacks on gold many ways (round 77: 46,080 versions, 1-minute = a coin flip before costs). This
round does two things: (A) replays one plain, fixed version of the rule on the user's own week, so every signal shows
(not only the ones the eye picks), and (B) runs the same rule on 2017-26. Own design, no questions.

## The rule (fixed now; shorts shown, longs the mirror)
- EMAs on 1-minute closes: 8, 13, 21 and 200 (the black line is taken to be EMA 200).
- Trend: the bar before the pullback has EMA 8 < 13 < 21 < 200.
- Retest: a bar's high reaches EMA 21 -> armed; the pullback high = the highest high since armed.
- Entry: within 15 bars of arming, the first red bar closing below EMA 8 -> sell at the next bar's open (bid).
  Cancelled if a bar closes above EMA 200 or 15 bars pass.
- Stop: pullback high + 0.1 x ATR14 (1-minute), at least 0.5 x ATR14 from the entry. Stop and target checked on the
  ask for shorts (bar high / low + spread); a tie in one bar -> the stop.
- Exits: X1 1R, X2 2R, X3 ride (out at the next open after a close back above EMA 21). All out after 240 bars.
- One trade at a time; a new setup needs a new retest after the trade ends. All hours.
- $ = R x $33 (the $1,650 demo at 2%).

## A. Replay on the user's week (fresh XM 1-minute data, 2026-11-23 -> 2026-12-05, read-only MT5 pull)
Spreads = the bars' own recorded spread. Every signal in the screenshot window and on 4 Dec, the week in $ (each
exit), wins / losses, the spread as a share of the stop. Chart: the screenshot window with every entry marked.
## B. 2017-26 history (data/m1, BUILD 2017-22, CHECK 2023-24, EXAM 2025-26), today's XM costs (round 27 "today")
Tries: 3 exits x (both sides, shorts only, longs only) = 9. Works if: BUILD n >= 300, average R > 0, t >= 2;
CHECK > 0; EXAM > 0; 1.5 x spread > 0 in all three. Also shown (not gates): no costs; London-New York hours only
(03:00-11:59 New York); trades a day, win %, $ a trade, $ a trading day.

Tool: `tools/round95.py` -> `results/round95/`. Live bots and the dashboard are NOT touched.

## Result (2026-12-06, `results/round95/replay.txt`, `history.txt`, `replay.png`): FAILED - the chart's winners are real, the losers are the ones the eye skips
- A. Replay on the user's own two weeks (23 Nov - 4 Dec 2026, XM's own spreads; spread $0.49 an ounce = 14% of the
  median $3.53 stop): the screenshot window has exactly 1 signal, a sell at 04:01 -> +2R = **+$66**. All of 4 Dec (a
  big trend day: -$100 then +$150 an ounce) with the 2R exit: 25 trades, 11 won / 14 lost, **+$264**. The same rule over
  the two weeks: 290 trades (29 a day), 89 won / 201 lost, **-$664** (1R exit -$1,409; ride -$2,119).
- B. 2017-26 at today's costs: 234,883 signals, median stop $0.80 an ounce, spread = 26% of the stop. **0 of 9 pass**;
  every version loses in every period (-0.17R to -0.43R, t -10 to -86): e.g. 2R both sides 2025-26 win 27%, -$6.18 a
  trade, ~26 trades a day = **-$160 a day**; 2017-22 -$11.29 a trade. Shorts lose more than longs. London-New York hours
  only: the same (-0.16R to -0.31R).
- No costs: every version is 0 (-0.02R to +0.03R) = a coin flip; the spread alone makes the loss (1.5 x spread worse).
Status: FAILED (backtest), as rounds 69 / 77 / 79 found. `results/round95/gold_m1_recent.csv` (raw prices) is not to be
committed.
