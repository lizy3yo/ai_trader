# Round 79 plan (written 2026-12-03, before any result): WHY gold's big moves don't pay - a deep dive

The user, after rounds 77-78 failed: "why? tho im seeing very huge move tho / like the one i sent / why it didnt work? /
i think you should dive deeper". Their charts (GOLD 1-minute, EMA ribbon) show a flat patch, then a staircase climb.
Rounds 69-78 tested ways to catch these moves and all failed. This round does not hunt for a winner first; it takes
the moves apart to find WHERE the money goes, then checks honestly whether anything visible at the moment of entry
separates the big moves from the false starts. Own design, no questions. GOLD only, XM minute data, New-York clock,
today's XM costs; 1R = entry - stop; $ = R x $33 (the $1,650 demo at 2%).

## Fixed versions (picked now, no selection): "buy the pullback in the ribbon, ride the staircase"
Round 77's engine: wave 3 ATR, pullback 23.6-50%, 2-bar turn, longs AND shorts, RIBBON (EMA 8 > 13 > 21 > 34 > 55),
London-New York hours (signals 03:00-11:59), exit SWING (stop raised under each new pullback low = ride the staircase).
- V1 = 1-minute bars (the user's chart), V5 = 5-minute, V30 = 30-minute.
- FIN = round 77's finalist (30-minute, long, measured-move target).
Big move = hindsight zigzag leg >= 10 x ATR14 of that bar size (a turn needs 3 ATR against the extreme), all years.

## A. How big is a "huge" move really, in dollars?
Per bar size and period: big moves per week, median big-move size in $ per ounce (= per 0.01 lot), the typical stop in
$, the typical spread in $, and the spread as a share of the stop (what each trade pays just to start).
## B. Where the money goes (the ledger)
For each fixed version and period: trades entered inside a big move in its direction vs all other trades (false
starts): count, win rate, $ a month from each group, total. Same ledger with NO costs (R27_MODE=gross) to separate
"the idea" from "the spread". Plus the ceiling with hindsight: $ a month if only the big-move trades were taken.
## C. How much of a caught big move ends up in the pocket
For every big move the version traded in: the share of the move's $ size kept by its trades, and where the rest went
(move done before the first entry / given back after the exit / spread). Trades per big move.
## D. Shakeouts: is the stop too tight?
Losing trades stopped at the first stop: share where price then went on to the 2R level within 240 bars. The same
signals with a fixed 2R target and the stop 0.25 / 0.5 / 1.0 / 2.0 ATR beyond the pullback low: $ a month per period.
## E. Good years vs bad years
$ per year for V1 / V5 / V30, next to how "trendy" gold was that year (share of 30-minute bars inside a big move;
gold's yearly move / total path). Each version's trades split by the daily trend (yesterday's close above / below the
50-day average, in the trade's direction): $ a month on each side, per period.
## F. Can anything at the moment of entry tell a big move from a false start? (the honest test)
All signals of the same setup on 1 / 5 / 30-minute bars, any hour, no ribbon filter (hour and ribbon become measures).
Label: price reached +3R before the first stop. 12 measures known at the signal close: hour, ATR vs its 20-day
average, wave size, wave speed (bars), pullback depth, pullback length, ribbon spread, 4-hour fan, daily trend (50-day
average), 20-day move, today's move so far, tick volume vs normal.
- Per measure: 5 equal groups (cut points from 2017-22 only); the best 2017-22 group by average R.
- A measure "tells them apart" if its best group has >= 100 signals and average >= +0.10R in 2017-22, AND average R
  > 0 and above that bar size's all-signal average in BOTH 2023-24 and 2025-26 (36 measures x bar sizes are tried, so
  this is a clue, not a pass).
- All 12 measures together: a gradient-boosted tree model trained on 2017-22 signals only; the top 20% by score in
  2023-24 and 2025-26 must average > 0 with $ a month > 0.
Any measure or model that tells them apart goes to round 80 as a full pre-registered strategy test (random timing,
1.5 x spread, nearby settings). None -> the honest answer is that the big moves are only visible afterwards.
## G. One real move, trade by trade (for the user)
The biggest 1-minute up-move in gold's last 30 days of data: V1's trades that day (time, entry, stop, exit, $), the
false starts before it, and a picture (1-minute candles, EMA 8 / 13 / 21 like the user's chart, entries and exits).

Tool: `tools/round79.py` -> `results/round79/results.txt` (+ `results_gross.txt`, `case_study.png`).
Live bots and the dashboard are NOT touched.

## Result (2026-12-03, `results/round79/results.txt` + `results_gross.txt` + `case_study.png`): the big moves DO pay - the false starts cost more
- Detector check: 33,429 one-minute long signals identical to round 77's. FIN reproduces round 77 ($33 / $5 / $24).
- A. A 1-minute "big move" (>= 10 ATR) is $4 an ounce in 2017-22, $7 in 2023-24, $20 in 2025-26 (~37 a week). The
  spread is 14-19% of a 1-minute stop (6-9% on 5-minute, 2-4% on 30-minute) - paid on every try.
- B. The ledger ($ a month at $33 risk, 2017-22 / 2023-24 / 2025-26):
| Version | Trades inside big moves | False starts (3 of every 4 trades) | Total | Total with NO costs |
|---|---|---|---|---|
| V1 1-minute | +$1,008 / +$988 / +$1,038 (win 48-52%) | -$1,765 / -$1,425 / -$1,641 (win 11-14%) | **-$757 / -$437 / -$604** | +$42 / +$294 / -$148 |
| V5 5-minute | +$245 / +$256 / +$309 | -$275 / -$302 / -$353 | -$30 / -$45 / -$44 | +$42 / +$18 / +$15 |
| V30 30-minute | +$91 / +$21 / +$80 | -$17 / -$24 / -$1 | +$74 / -$3 / +$80 | +$86 / +$15 / +$82 |
- C. Of each big move a version traded in, the median 52-65% was already gone before the first entry (the rule needs
  a wave + a pullback + a turn before it can buy), 19-41% was given back after the exit, the spread took 0.3-2.8%;
  the median kept is -9% to +22% of the move (mean +8% to +28%). One trade per move.
- D. 55-71% of trades that lost a full stop later reached the 2R level (shakeouts). Wider stops shrink the 1-minute
  loss (-$917 -> -$323 a month at 2 ATR) but never make it positive. 30-minute with a 2R target is positive at every
  stop width (0.5 ATR: +$23 / +$12 / +$34 a month).
- E. V1 lost in every year 2017-2026 (-$5,000 to -$12,400 a year at $33 risk); V30 was up in 9 of 10 years. Gold
  spends 21-32% of its time in big moves every year. Trading with the daily trend helps 30-minute a little.
- F. No single entry-time measure separates big moves from false starts out of sample. The 1- and 5-minute models
  collapse (5-minute: score quality 0.82 in 2017-22 -> 0.50 = coin flip after). The 30-minute model (0.79 -> 0.54 /
  0.54) kept its top 20% positive: +$23 / +$64 a month in 2023-24 / 2025-26 -> a clue, tested in round 80.
- G. 2026-11-23: gold jumped $78 an ounce in 36 minutes (08:54-09:30 New York). The rule sold the dip at 07:23
  (-$33), then could only buy at 09:09 after the first pullback, at $3,665 - 69% of the move already done - with a
  $14 stop; price peaked at $3,689 (+1.7R) and gave it all back (stopped 12:45, -$33). At any hour: 4 tries, 4 losses.
- In plain words: the big moves are real and the trades inside them make good money, but at the moment of entry a
  pullback that starts a big move looks the same as the three that fizzle, and each fizzle costs a full stop. On
  1-minute bars the spread turns "about break-even" into a big loss.
Status: DIAGNOSTIC done. One clue (30-minute entry-time model) -> round 80. Live bots NOT changed.
