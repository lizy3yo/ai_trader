# Intraday round 6 plan (written 2026-11-30, before any result)

User: "your goal is to find or create a strategy non stop" (day trading / scalping, profit per day or month).
Three professional ideas never tested here (checked against `results/yt_hunt/TESTED_FAMILIES.md`):

## Common rules
- XM 1-minute bars (bid) in New York time, `data/m1/`. Spread per minute = max(recorded spread, the median recorded spread of
  the last 12 months scaled by price) - the same XM cost floor as earlier rounds; longs buy the ask, shorts sell the bid.
- Bot fill: a signal seen in minute i is filled at minute i+1's open. Stop first if stop and target share a minute.
- BUILD 2017-22, CHECK 2023-24, EXAM 2025-26 (printed only for what passes BUILD + CHECK).
- Gates for B and C: G1 BUILD >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years positive; G2 CHECK average
  >= +0.03R and per-day t >= 1.5; G3 EXAM average > +0.03R, per-day t >= 2, half of the months positive.
- Dollars: 1R = $33 (2% of $1,650).

## A. Meta-labeling the US100 / US500 volatility breakout (Lopez de Prado, "Advances in Financial ML", ch. 3)
The breakout itself is unchanged (`tools/vbo_exits.py` BASE: levels = 09:30 open +/- 0.5 x yesterday's session range,
bot fill, stop at the open (max 2 units), flat 15:55). A second model decides whether to TAKE each signal.
- Features known at the fill: minutes from 09:30 to the trigger; side; gap (open - previous close) / unit, signed by side;
  yesterday's range / 14-day average; 14-day / 100-day average range; 5- and 20-day move / unit, signed; yesterday's body /
  unit, signed; where yesterday closed in its range, signed; the previous breakout trade's R; the move before the trigger /
  unit; weekday; index flag.
- Label: trade R > 0. One model for both indices (more data).
- Walk-forward: for each year 2019-2026, train only on trades before 1 January of that year (from 2017), predict that year.
  Take a signal if the predicted win chance >= the training win rate.
- Models (fixed, not tuned): A1 HistGradientBoosting (depth 3, learning rate 0.05, 200 trees, min leaf 50, L2 1.0);
  A2 logistic regression (standardised features, C = 1).
- Pass: on BOTH indices, in 2019-22, 2023-24 AND 2025-26, the filtered trades have a higher average R and a higher
  risk-adjusted return (avg / sd x sqrt(trades a year)) than all breakout trades of the same years, keeping >= 40% of them.

## B. Overnight-range breakout and fade (US100, US500, US30, US2000, GOLD; 09:30-15:55 NY)
Overnight range = high / low from the previous trading day's 18:00 to 09:29 (>= 300 minutes); skip days whose 09:30 open
is outside it. A = 14-day average session range (past only).
- Breakout, first touch after 09:30 (ask high >= ON high -> long; bid low <= ON low -> short; both in one minute -> none);
  stop at B1 the overnight midpoint, B2 the 09:30 open, B3 the level -/+ 0.25 x A; no target; flat 15:55.
- Fade (until 12:00): after the first touch, a 5-minute close back inside -> enter against the break; stop at the session
  extreme so far + 0.1 x A; target B4 the overnight midpoint, B5 the other side of the range; flat 15:55.
One trade a day. 5 configs x 5 markets + pooled = 30 tests.

## C. Intraday index pairs (relative value): (US100, US500), (US30, US500), (US2000, US500) 09:30-15:55; (GER40, EU50) 03:00-11:25
5-minute closes. beta = OLS slope of 5-minute log returns A on B over the previous 60 sessions; spread s = (log A - log A at
the open) - beta x (log B - log B at the open); sigma = sd of 5-minute spread changes over the previous 60 sessions;
z = s / (sigma x sqrt(bars since the open)). From 30 minutes after the open until 60 minutes before the end: |z| >= zk ->
trade the spread back (sell the rich leg, buy the cheap one, beta-weighted); exit when z crosses 0, stop when |z| >= zk + 1.5
(checked on 5-minute closes, filled next minute), flat at the end; max 3 trades a day, one at a time. Both legs pay their spread.
R = profit (log-return units) / (1.5 x sigma x sqrt(bars at entry)). zk in {2.0, 2.5, 3.0}: 12 tests + 3 pooled.

Tool: `tools/intraday_r6.py` -> `results/intraday_r6/results.txt`.

## Result (2026-11-30, `results/intraday_r6/results.txt`): FAILED, 0 pass
- A meta-labeling: both models REMOVE good trades in 2019-22 (US100 Sharpe 1.40 -> 0.90, US500 1.07 -> 0.58-0.74; $62 -> $26-28
  and $48 -> $16-22 a month at $33 risk). Only 2023-24 improved slightly. The breakout stays unfiltered.
- B overnight range: 0 of 30 pass. Best US100 breakout with the stop at the open +0.205R in 2017-22 and +0.209R in 2023-24
  (about +$6.80 a trade) but per-day t only 1.4 / 1.1 (the same US100 trend-day effect as the volatility breakout, weaker);
  every other index and gold flat or negative; fades lose everywhere (pooled -0.08 to -0.09R).
- C intraday index pairs: 0 of 15; -0.27 to -0.35R pooled (two spreads per trade vs a small, slow convergence).
