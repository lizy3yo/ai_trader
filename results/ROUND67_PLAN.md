# Round 67 plan (written 2026-12-01, before any result): gold at round-number price levels

Osler (2003, 2005) found that FX take-profit orders cluster AT round numbers (price tends to stall / reverse there)
and stop orders cluster just BEYOND them (price tends to run once through). Round numbers were tested on FX majors,
indices and BTC (intraday round 5: fail) but never on gold, where $25 / $50 levels are watched by many traders.
Own design, no questions. GOLD, XM minute data, New-York clock, today's XM costs and swaps. ATR = 14-hour ATR from the
last completed hourly bar.

## Candidates (4)
- REJECT-50 / REJECT-25: the first touch of a $50 (or $25) multiple in at least 24 hours -> fade it with a limit order
  at the level (approaching from below: sell; from above: buy); stop 0.5 ATR beyond the level, target 1 ATR back,
  time exit after 8 hours.
- BREAK-50 / BREAK-25: an hourly close through a $50 (or $25) multiple that was not crossed by an hourly close in the
  previous 24 hours -> follow at the next minute's open; stop 1 ATR, target 2 ATR, time exit after 8 hours.
1R = the stop; $ = R x $33.

## Pass (each candidate) - as round 52 for a single market
1. BUILD 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, beats >= 95% of 200 random-timing
   draws (same side, same stop / target as shares of price, same time limit, random day within +-60 days).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round67.py` -> `results/round67/results.txt`.

## Result (2026-12-01, `results/round67/results.txt`): 0 of 4 pass - fading gold's round numbers reliably loses
| Candidate | 2017-22 | 2023-24 | 2025-26 | Beats random |
|---|---|---|---|---|
| REJECT-50 (fade the first touch of a $50 level) | 379 trades, -0.19R, $-32/mo, t -5.16 | -0.18R, $-40/mo | -0.08R, $-53/mo | 0% |
| REJECT-25 | 744, -0.10R, $-35/mo, t -4.28 | -0.08R | -0.07R, $-62/mo | 0% |
| BREAK-50 (follow an hourly close through a $50 level) | 358, +0.02R, $3/mo, t 0.59 | +0.01R | +0.02R, $11/mo | 90% |
| BREAK-25 | 668, +0.01R, $3/mo | 0.00R | -0.01R | 94% |
- In plain words: betting that gold bounces off a $25 / $50 level loses in every year (0 of 10 years up; much worse than
  random entries) - price tends to push THROUGH round numbers (Osler's stop-order clustering). But following the
  push-through only breaks even after costs. Practical lesson: do not place counter-trend limit orders at gold round
  numbers. (A "follow the first touch" version was not tested: the idea comes from seeing all three periods.)
Status: FAILED (0 of 4). Live bots NOT changed.
