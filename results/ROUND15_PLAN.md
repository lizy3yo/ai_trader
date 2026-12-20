# Round 15 plan (written 2026-11-30, before any result; written while round 14 was still running)

Non-stop search, no questions (user). Scope: GOLD, 7 FX majors, BTC, ETH.

## A. FX cross-sectional momentum (Menkhoff, Sarno, Schmeling & Schrimpf 2012, JFE "Currency momentum strategies")
8 currencies (USD, EUR, GBP, JPY, CHF, CAD, AUD, NZD). At 12:00 New York on the last business day of each month, rank them
by their return against the USD over the past L months (USD = 0), using XM 1-hour closes. Long the top 2, short the bottom
2, hold to the next month-end. Implemented on the 7 USD pairs: each non-USD currency's weight w = +1 / -1 / 0 is held on its
USD pair (the USD weight is the balance, so a USD in the top or bottom is automatic).
Each leg: entry at the 12:00 NY 1-hour bar open, stop 3 x ATR(20 daily); leg risk = 1/4 of 1R ($33 / 4). A leg that keeps
the same sign next month is held (no new spread); a stopped leg stays flat until the next month-end. XM spread floor,
longs buy the ask, swaps at current XM rates every night held (triple on the MT5 triple day).
L in {1, 3, 12} months = 3 configs.

## B. Time-series momentum, 10 markets (Moskowitz, Ooi & Pedersen 2012, JFE)
GOLD, 7 FX majors, BTC, ETH. At the same monthly time: long a market if its past-L-month return > 0, else short (crypto:
long or flat, never short - XM crypto shorts pay swap too, and the plan keeps the crypto bots' long-only convention).
Same leg mechanics as A; each market risks 1/10 of 1R. L in {3, 12} = 2 configs.

Gates for A and B (portfolio, monthly sums of R; $ = R x $33):
BUILD 2017-22 (72 months): mean month > 0, monthly t >= 2, >= 4 of 6 years up;
CHECK 2023-24: mean month > 0, monthly t >= 1; EXAM 2025-26 (to 2026-11): mean month > 0, >= half the months up.

## C. Gold around the London gold auctions (the old AM / PM "fix"; Abrantes-Metz & Metz 2014 found price falls into the
PM fix before the 2015 reform)
Daily on XM GOLD 1-minute bars, London clock: C1 SHORT 14:00 -> 15:00 (into the PM auction); C2 LONG 15:00 -> 16:00 (after
it); C3 SHORT 10:00 -> 10:30 (into the AM auction); C4 LONG 10:30 -> 11:30 (after it). Stop 2 x sigma, sigma = sd of the
same window over the previous 60 days; R = profit / sigma. Common rules as round 14 (spread floor, minute-open fills).
Gates (standard, single market): BUILD 2017-22 >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years up;
CHECK >= +0.03R, t >= 1.5; EXAM > +0.03R, t >= 2, >= half the months up.

EXAM is shown only for what passes BUILD and CHECK. Any pass gets the lot-size check at $1,650.
Tool: `tools/round15.py` -> `results/round15/results.txt`.

## Result (2026-11-30, `results/round15/results.txt`): FAILED, 0 pass
- A FX cross-sectional momentum: 0 of 3; BUILD -$3 to -$6 a month (t -1.2 to -2.9), CHECK also negative. Currency
  momentum is negative on XM majors in 2017-24.
- B time-series momentum, 10 markets: 0 of 2. L3 +$9.8 a month in BUILD but t 0.5 with a -$1,422 worst drop (all of it
  ETH's 2017 run; every FX leg and gold lose); L12 about $0. CHECK negative / flat.
- C gold around the London auctions: 0 of 4; BUILD -0.05 to -0.27R a trade (the pre-2015 fall into the PM fix is gone).
