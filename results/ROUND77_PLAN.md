# Round 77 plan (written 2026-12-03, before any result): MAX TEST on gold - buy the pullback to catch the big move

(An FX-majors version of this plan was written first and dropped before anything ran: the user said "no what i want you
to do is in gold / lets do the max test on gold only" and "what i want is to get the pullback to always capture the big
move".)

Round 74 tried 96 versions of "wave -> pullback -> enter for the next wave" on gold (15m-2h): 0 qualified, 23 of 96
positive in 2017-22, but 74 of 96 positive in 2025-26 (gold's big rally). This round tries every reasonable way to
build the idea on gold - from 1-minute bars (the user's charts) to 4-hour bars - and measures directly how often each
version catches the big moves and what that costs. Own design, no questions. GOLD only, XM minute data, New-York
clock, today's XM costs and swaps. 1R = entry - stop; $ = R x $33. Selection on 2017-22 only.

## Engine (round 74 rules, generalised; one detector run per setting, filters applied afterwards)
- Wave: price rises >= IMP x ATR14 (of the bar size) from the lowest low since the last reset (short = mirror).
- Pullback: falls back between ZMIN and ZMAX of the wave; deeper = void (restart from the pullback low); a new high
  first = the wave just extends.
- Entry: a bar closes above the highest high of the NTURN bars before it while still below the wave high -> buy at the
  next minute's open. No signals from bars closing 16:00-18:59 New York (rollover spread). After a signal the next wave
  is measured from the pullback low, so a staircase gives a signal at every step.
- Stop 0.25 ATR beyond the pullback low (at least 0.5 ATR from entry). Time cap 240 bars. One position at a time.

## Grid (46,080 versions)
- Bar size: 1 / 3 / 5 / 15 / 30 / 60 / 120 / 240 minutes (8)
- Wave size IMP: 2 / 3 / 4 / 6 ATR (4)
- Pullback zone: 14.6-38.2% / 23.6-50% / 38.2-61.8% / 50-78.6% / 23.6-78.6% (5)
- Turn: close above the last 1 / 2 / 3 / 5 bars' highs (4)
- Side: LONG / SHORT (2)
- Trend filter at the signal bar: NONE / RIBBON (the user's EMA ribbon on the same bars stacked: EMA8 > 13 > 21 > 34 > 55
  for longs) / HTF (last finished 4-hour bar's EMA8 > 13 > 21 for longs) (3)
- Session: ALL / ACTIVE (signal bars closing 03:00-11:59 New York = London + New York morning) (2)
- Exit: R2 (target 2 x risk) / MM (target = pullback low + wave size) / T8, T21, T55 (ride until a close through EMA8 /
  21 / 55) / SWING (no target; the stop is raised to 0.25 ATR beyond each new pullback low the detector finds while in
  the trade - the staircase trail) (6)

## A. Selection on 2017-22 ONLY
Qualifies if in 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 4.0 (stricter than usual because 46,080
versions are tried), >= 4 of 6 years up. Top 3 by t = finalists. Shown: versions positive per period and per bar size.
## B. Finalists' one try (cannot be redone)
Beats >= 95% of 200 random-timing draws in 2017-22 (same side, stop / target as shares of price, same hold, random day
+-60 days, same clock; SWING / ride exits copied as a time exit with the same first stop); 2023-24 average > 0 and t >=
1.0; 1.5 x spread 2017-22 and 2023-24 > 0; 2025-26 average > 0 and $/month > 0.
Passing finalists: nearby settings in the same run (each grid setting one step either way); robust if >= 2/3 of the
neighbours have 2017-22 average > 0 with t >= 2.0, 2023-24 > 0 and 2025-26 > 0. Lot check (0.01 lot gold = 1 oz).
## C. "Always capture the big move" (the user's goal), 2017-22
Big moves = hindsight zigzag legs on each bar size (a turn needs 3 x ATR14 against the extreme; a big move is a leg >=
10 x ATR14). A version "catches" a big move if it entered a trade in that direction inside the leg that made >= +1R.
Shown per bar size: the share of big moves each version catches, and the best $/month among versions catching >= 30% /
50% / 70% / 90% of them (the price of "always" being in).
## D. Tailoring honestly (walk-forward)
Every year 2020-2026: take the version (of all 46,080) with the best monthly t over the 3 years before (>= 60 trades,
average > 0) and trade it for that year (TOP1), and the average of the best 10 (TOP10). Stitched 2020-26 result in
$/month, per year. Tailoring "works" if 2020-26 > 0 with t >= 2.0 and 2025-26 > 0.
## E. Before costs (information only)
The same grid with no spread and no swaps (R27_MODE=gross): how many versions are positive in each period. Selection
never uses this run.

Engine check before the run: (2-hour, 3 ATR, 23.6-50%, 3-bar turn, LONG, NONE, ALL, R2) must reproduce round 74's
gold line (138 trades, +0.176R, t 1.28 in 2017-22).
Tool: `tools/round77.py` -> `results/round77/results.txt` (+ `results_gross.txt`).

## Result (2026-12-03, `results/round77/results.txt` + `results_gross.txt`): 0 pass - gold's pullbacks do not reliably give the next wave
Engine check matched round 74 exactly (138 trades, +0.176R, t 1.28). Grid 611 s.
| Bar size | positive 2017-22 / 2023-24 / 2025-26 (of 5,760) at today's costs | before costs (2017-22) |
|---|---|---|
| 1 min | 21 / 56 / 239 | 1,886 |
| 3 min | 204 / 617 / 870 | 2,196 |
| 5 min | 551 / 1,447 / 1,302 | 2,675 |
| 15 min | 2,165 / 1,416 / 3,242 | 3,694 |
| 30 min | 2,405 / 2,089 / 3,733 | 3,168 |
| 1-4 hours | 2,149-3,034 / 2,442-2,771 / 3,115-3,616 | 2,664-3,136 |
- 1-3 minute bars (the user's charts): even before costs only a third of versions are positive in 2017-22 (no better
  than a coin flip); with XM's spread almost none are. The spread (~$0.50 now) is a large share of a 1-minute wave.
- 2017-22 top list = one family: LONG, ribbon (or 4-hour fan) stacked, London / New York hours, 15-30 minute bars.
  1 version qualified (t >= 4): 30-min, wave 3 ATR, pullback 23.6-50%, 2-bar turn, LONG, RIBBON, ACTIVE, measured-move
  target - $33 / $5 / $24 a month, beats random 100%, but 2023-24 t 0.36 -> fail.
- "Always catch the big move": no version catches 90% of big moves (>= 10 ATR legs). The best catchers get 50-85% and
  make ~$0-37 a month in 2017-22 (1-30 min catchers lose $3-2,057 a month). The profitable versions catch only 15-45%:
  catching more means many more false starts.
- Walk-forward tailoring (each year re-pick the best of 46,080 on the 3 years before): $22 a month 2020-26, t 1.71
  (best-10 average $8, t 0.86) -> tailoring does not work (needed t 2.0).
Status: FAILED (0 pass). Gold ribbon-pullback long family checked in round 78. Live bots NOT changed.
