# Round 94 plan (written 2026-12-05, before any result of this round): gold AMD deep dive - every confluence

The user: "can you dive deeper into it / lets find a gem out of nothing / add all confluences you might think of and
tailor it properly to gold". Round 93 found plain AMD loses on 10 markets. This round builds AMD the full ICT way for
gold only: two sessions, three entries (incl. market-structure shift and FVG), nine confluences, five exits. Then a
guarded search for the best mix of confluences. Own design, no questions.

## Data, periods, costs
GOLD minute data (XM, New York clock, trading day 17:00 -> 17:00 New York), BUILD 2017-22, CHECK 2023-24, EXAM
2025-26. Today's XM spread (round 27 "today"), also 1.5 x spread and no costs. Longs fill at the ask, exit at the
bid. Swaps on rollovers. $ at $33 a trade ($1,650 at 2%). Daily ATR(14), SMA(20), 5-minute ATR(14) known before use.
Dollar index (DXY) stand-in for SMT: ICE weights without SEK on XM minute closes of EURUSD, USDJPY, GBPUSD, USDCAD,
USDCHF (a close older than 5 minutes = missing). Big USD news days: NFP / CPI / FOMC (`data/news_events.csv`).

## Sessions (accumulation range -> manipulation window)
- LON: range 19:00-23:59 New York (Asia); sweep and entry 01:00-04:59 (London killzone).
- NY: range 00:00-07:59 New York (midnight to pre-New York); sweep and entry 08:00-10:59 (New York killzone, 08:30
  data, 09:30 stock open).
A sweep = a 5-minute bar trading beyond the range edge. If both edges are taken before the entry -> no trade. One
trade a session a day.
## Entries (long after a low sweep; shorts the mirror)
- E1 reclaim: first 5-minute close back inside the range, enter the next minute.
- E2 MSS (market-structure shift): first 5-minute close above the highest high of the six 5-minute bars before the
  bar that made the sweep low (updated as the low extends), enter the next minute.
- E3 FVG: after E2's shift, the latest bullish fair-value gap between the sweep low and the shift bar (bar low > high
  two bars before); buy limit at its middle for 60 minutes; cancelled if the stop level trades first.
Stop for all: the sweep low - 0.05 daily ATR, at least 0.1 daily ATR from the fill.
## Exits
X1 the other side of the range; X2 2R; X3 3R; X4 break-even after +1R, then 3R; X5 no target. All out at 16:00 NY.
## Confluences (yes / no at entry, the way ICT teaches them, for a long; shorts mirror)
C1 trend: yesterday's close above SMA(20). C2 discount: entry below the midnight open. C3 big liquidity: the sweep
also took yesterday's low. C4 SMT: the DXY stand-in did NOT make a higher high above its own range high while gold
swept its low. C5 tight range: range / daily ATR below its own median of the 60 days before. C6 displacement: the
trigger 5-minute bar is >= 1.5 x the 5-minute ATR. C7 fast rejection: trigger within 30 minutes of the first sweep.
C8 mid-week: Tuesday-Thursday. C9 shallow sweep: the sweep went less than 25% of the range beyond the edge.
Extra (search only): N big USD news day, V high volatility (daily ATR14 > ATR100).

## Part 1 - the confluence score (pre-registered, nothing fitted)
Score = number of C1-C9 that are yes. Report average R by score 0-9 (does more confluence help?).
Gate tries: 2 sessions x 3 entries x 5 exits x score >= 0 / 4 / 5 / 6 / 7 = 150.
Works if: BUILD n >= 100, average R > 0, t >= 2; CHECK > 0; EXAM > 0; 1.5 x spread > 0 in all three; then beats random
timing (same side, stop / target in daily ATR, clock time, holding time, random day +-60 days; 200 draws) in >= 90%
in BUILD and CHECK + EXAM.
## Part 2 - the search for a gem (data-mined, so judged harder)
For each of the 30 setups (session x entry x exit): every mix of 1-3 conditions from the 22 yes/no literals (C1-C9, N,
V, each as yes or no), n >= 80 in BUILD; ranked by BUILD t. Noise ceiling: the same search on BUILD with the trade
results shuffled 50 times; the 95th percentile of the best t found by chance.
A mined gem counts only if: BUILD t > the noise ceiling, CHECK > 0, EXAM > 0, CHECK + EXAM together t >= 2,
1.5 x spread > 0 in all three, and random timing as in Part 1. The top 10 by BUILD t are shown with their CHECK / EXAM.

## Reported
A. Each setup, all trades and score >= 5: trades a year, win%, avg R with / without costs, $ a trade, $ a weekday.
B. Average R by score 0-9 (each session x entry, exit X1 and X5), BUILD and CHECK + EXAM.
C. Each confluence alone: avg R with it vs without it (pooled over sessions and entries, exit X1), BUILD and CHECK+EXAM.
D. Part 1 gate. E. Part 2 search, noise ceiling, top 10, verdict. F. Random timing for any survivor.

Tool: `tools/round94.py` -> `results/round94/results.txt`. Live bots and the dashboard are NOT touched.

## Extra check (added 2026-12-05 after seeing parts A-E, before running it): the two leads on other markets
Two leads came out of the gold results (found by looking, so not proof): L1 = NY session, E2 MSS, exit X2 2R, only when
the sweep also took yesterday's high / low (C3), the shift bar is NOT a displacement bar (not C6) and the sweep is NOT
shallow (not C9) - the top mined mix that stayed positive in CHECK and EXAM; L2 = NY session, E1 reclaim, exit X1,
only on NFP / CPI / FOMC days. Both are run UNCHANGED on the 7 FX majors, BTC and ETH (no SMT needed). A lead is
real only if, pooled over those 9 markets, 2017-26 average R > 0 with t >= 2, BUILD > 0 and CHECK + EXAM > 0 at
today's costs, and > 0 at 1.5 x spread.

## Result (2026-12-05, `results/round94/results.txt`): no gem - more ICT confluence does not help gold AMD, often hurts
- Part 1 (score, pre-registered): 150 tries, **0 pass BUILD**. Average R by score does not rise with more confluences;
  in New York it falls (NY MSS: score 4 +0.12R, score 7 -0.15R, score 8 -0.28R in BUILD). Days where 8-9 of the 9
  line up are among the worst (NY reclaim score 9: -0.58R; London reclaim score 8: -0.16R / -0.70R).
- Each confluence alone (exit X1, BUILD | CHECK + EXAM): "discount" (buy below the midnight open) HURTS (-0.105 vs
  -0.029 | -0.120 vs -0.012); a shallow sweep HURTS (-0.113 vs -0.051 | -0.128 vs -0.052); trend and displacement do
  nothing; SMT vs the dollar index flips sign between periods; a tight Asian / London range helps (-0.043 vs -0.148 |
  -0.075 vs -0.129) and NFP / CPI / FOMC days help (+0.039 vs -0.107 | -0.003 vs -0.113), but neither turns positive.
- Best plain setup: NY FVG entry, ~41 trades a year, about break-even (-0.01R to +0.006R, $-0.37 to +$0.19 a trade);
  no-cost +0.05R, so the spread takes all of it. London is worse everywhere (-$3 to -$8 a trade).
- Part 2 (search, 46,860 mixes): best BUILD t 2.8, under the noise ceiling (2.98 per setup, 3.33 overall): what
  shuffled results reach by chance. 0 gem candidates. Closest: NY MSS after a sweep that also took yesterday's
  high / low, calm shift bar, deep sweep, 2R: +0.255 / +0.150 / +0.212R (n 96 / 42 / 28), ~17 trades a year, +$7.30 a
  trade, $1,212 in 10 years at $33 a trade (~$0.50 a weekday), worst drop -$221.
- Extra check (G): both leads run unchanged on the 7 FX majors + BTC + ETH LOSE: L1 -0.090R (t -3.8, -$2.97 a trade),
  L2 news-day NY reclaim -0.124R (t -3.7, -$4.08 a trade). The gold leads are chance patterns, not a real effect.
Status: FAILED (backtest). AMD with every ICT confluence has no edge on gold after costs. `results/round94/*.pkl` and
`results/round94/dxy.npy` must not be committed.
