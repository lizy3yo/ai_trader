# Intraday round 5 plan (written 2026-11-30, before any result)

User: "we should still test - a profitable strategy per day or per month - day trading or scalping - industry standard".
About 170,000 intraday setups were tested before (scalp rounds 1-4, day-trade rounds, Ultra Low, session EMA, ML, news,
ICT, YouTube hunt); only the US100 / US500 volatility breakout passed. This round tests the three intraday ideas from the
professional / academic literature that were never tested here (checked against `results/yt_hunt/TESTED_FAMILIES.md`):

1. **Passive limit-order entries** (liquidity provision). Every earlier scalp entered with a market order after a signal.
   Professional scalpers rest limit orders at the extremes instead. Tested as VWAP-band fades.
2. **Round numbers** (Osler 2003, 2005: take-profit orders cluster at round numbers -> reversals there; stop-loss orders
   cluster just beyond them -> moves accelerate through). Tested before on gold only (`g6i_round`), never on FX / indices / BTC.
3. **Intraday periodicity** (Heston, Korajczyk & Sadka 2010: a half-hour's return repeats at the same half-hour on later
   days). Walk-forward by construction: the signal uses only the past N days.

## Data, costs, fills (same as `results/SCALP_SEARCH_PLAN.md`)
- XM MT5 1-minute bars (bid), `data/m1/`, loaded with `tools/scalp_search.load` (New York time). XM's recorded spread of
  each minute: ask = bid + spread. Longs buy at the ask and sell at the bid; shorts the reverse.
- Markets (standard test universe): EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, US500Cash, US100Cash.
- Sessions (NY time), all trades flat at the end: indices 09:30-15:55; FX / gold / BTC 03:00-12:00 (London + overlap, the
  cheapest hours per `results/SESSION_PLAN.md`).
- A resting **limit** order fills only when the price trades THROUGH it by one point (buy limit: ask low <= limit - 1 point),
  at the limit price, or at the bar's open if the bar opens beyond it. A **stop** order fills at its price or the open if
  gapped. Stop and target in the same minute -> stop first. A stop can hit in the entry minute; a target cannot.
- R = profit / initial stop distance. Dollars: 1R = $33 (2% of the $1,650 demo) and $10 (2% of $500).
- A = ATR(14) of completed 5-minute bars (past only).

## Families and fixed grids (both sides; at most 4 trades a day per market and config)
**F1 VWAP-band limit fade.** VWAP and its standard deviation (tick-volume weighted, typical price) anchored at the session
open. Orders live from 30 minutes after the open until 60 minutes before the end. Each minute: buy limit at VWAP - k x SD,
sell limit at VWAP + k x SD (from the previous minute's values). Stop s x SD beyond the fill; target = the VWAP (resting
limit, updated each minute); 60-minute time stop; flat at the session end. Cost gate: trade only if s x SD >= 4 x spread.
k in {1.5, 2.0, 2.5} x s in {1.0, 2.0} = 6 configs.
Control (not gated, reported to measure the limit-order benefit): the same rule entered with a market order at the next
minute's open after a minute closes beyond the band.

**F2 Round numbers.** Levels: FX every 0.0100 (USDJPY 1.00), GOLD $10, BTC $1,000, US100 100 points, US500 50 points.
A level counts once per session per direction and only if the last 30 minutes did not come within d = 0.1 x A of it.
- Reject (take-profit cluster): approaching from below, sell limit at level - d; from above, buy limit at level + d.
  Stop m x A beyond the level; target tg x the stop distance.
- Break (stop cascade): approaching from below, buy stop at level + d; from above, sell stop at level - d.
  Stop m x A on the other side of the level; target tg x the stop distance.
m in {1, 2} x tg in {1, 2} x {reject, break} = 8 configs.

**F3 Intraday periodicity.** 30-minute slots inside the session (indices 13, others 18). For day d and slot s: mean and
t-stat of the same slot's return over the previous N trading days. Long the slot if t > tau, short if t < -tau; enter at the
slot's open, exit at its last minute's close; protective stop 1 x ATR(14) of 30-minute bars (= 1R).
N in {20, 40, 60} x tau in {0.5, 1.0, 2.0} = 9 configs.

23 gated configs, each scored on all 11 markets and pooled across them (equal R per trade): 276 tests.

## Periods and gates (unchanged from the scalp searches)
BUILD 2017-22, CHECK 2023-24, EXAM 2025-26 (run once, only for configs that pass BUILD + CHECK, at most the 10 best by
CHECK per-day t).
- G1 BUILD: >= 250 trades, average >= +0.05R after costs, per-day luck score (t) >= 3, >= 4 of 6 years positive.
- G2 CHECK: average >= +0.03R and per-day t >= 1.5.
- G3 EXAM: average > +0.03R, per-day t >= 2, at least half of the months positive.
- Chance: 276 tests at t >= 3 -> about 0.4 pass G1 by luck.
- A G3 pass is then checked like every bot before it: double spread, a one-minute-late fill, XM minimum lots at $500 and
  $1,650 (`tools/lot_check.py` rule), and shown as dollars a month, worst month and worst drop.

Tool: `tools/intraday_r5.py` -> `results/intraday_r5/results.txt` (+ per-config table `configs.csv`).

## Result (2026-11-30, `results/intraday_r5/results.txt`): FAILED, 0 of 276
Not one test was even positive in BUILD 2017-22 after costs (best single market -0.07R); none reached CHECK or the exam.
Pooled 11 markets, average per trade after XM spreads (1R = $33 at 2% of $1,650):
- F1 VWAP-band limit fade: -0.18 to -0.20R (about -$6.30 a trade). The same fade with a MARKET order: -0.15 to -0.18R.
  Limit orders were worse: they fill exactly when the price keeps running through them (adverse selection).
- F2 round numbers: reject -0.21 to -0.35R, break -0.21 to -0.49R.
- F3 half-hour periodicity: -0.22 to -0.24R on 9-108 trades a day pooled.
Diagnostic with zero spread (`results/intraday_r5/gross_diagnostic.txt`, `tools/intraday_r5_gross.py`): F1 limit -0.04 to -0.05R
(no edge even before costs), F1 market about 0, F2 -0.01 to -0.17R, F3 +0.00 to +0.02R (t up to 2.8, FX and gold) - a real
but tiny seasonality that the spread (~0.24R a trade) outweighs about 10 times. No new day-trade or scalping edge.
