# Re-measuring the round-2 day trades against their real stops (written 2026-11-28, before any result)

Round 2 (`DAYTRADE_SEARCH_PLAN.md`) scored every trade in a fixed unit (0.5 x the daily range, 2-unit disaster stop).
For the volatility breakout that hid the edge: measured against its real stop (the open) it became the best day trade
(+0.12 x risk, t 4.4, every year up). The two sibling families had the same problem, so they are re-scored the same way:
result per trade = profit / the real initial stop distance (what 2% risk sizing actually earns).

## Rules (New York cash session 09:30-15:55; XM 1-minute bars, recorded spreads; one trade a day)
ORB all-day: range = high / low of the first 15 / 30 / 60 minutes; first 5-minute close beyond it -> trade at the next
minute's open; stop = the other side of the range (never wider than 1 x the 14-day average range); no target; flat 15:55.
Noise area (Zarattini et al.): sigma(t) = 14-day average of |price / open - 1| at the same minute; upper / lower = open x
(1 +/- sigma); checked every 30 (or 15) minutes; above upper -> long, below lower -> short; trailing stop = max(upper,
session VWAP) for longs (min(lower, VWAP) for shorts) checked at the checkpoints; flat 15:55. Initial risk = distance from
entry to the trailing level (at least 0.1 x the 14-day average range).
Markets: US100, US500 (where the breakout works), GOLD (COMEX 08:20-13:25) as a check.

## Choice and gates
On BUILD 2017-22 only, per market and family, pick the setting with the highest per-day luck score. Then, unchanged:
CHECK 2023-24 and EXAM 2025-26. Joins the income system if: BUILD t >= 3, positive in CHECK and in EXAM, positive with a
next-minute fill and with double spread, and its daily results correlate < 0.7 with the US100 / US500 breakout (otherwise
it is the same trade again and adds no new income).

## Result (2026-11-28, `tools/daytrade_remeasure.py` -> `results/daytrade/remeasure.txt`): nothing joins
| Market / family | Chosen on BUILD | BUILD | CHECK | EXAM | Verdict |
|---|---|---|---|---|---|
| US100 ORB all-day | 15m | +0.008 (t 0.2) | +0.073 | -0.004 | out (no edge) |
| US100 noise area | 30m x1.25 | +0.182 (t 1.7) | +0.274 (t 1.6) | +0.175 (t 0.7) | out (t < 3); next-minute fill +0.137, double spread +0.027, corr 0.55 -> watch item |
| US500 ORB all-day | 15m | +0.017 (t 0.5) | +0.011 | +0.040 | out |
| US500 noise area | 30m x1.25 | +0.143 (t 1.2) | -0.013 | -0.095 | out |
| GOLD ORB all-day | 60m | -0.022 | +0.004 | -0.035 | out |
| GOLD noise area | 30m x1.0 | -0.261 (t -2.6) | -0.182 | -0.130 | out (loses) |

The volatility breakout's jump after re-measuring was specific to it: its stop (the open) is tight relative to its
winners. The ORB range stop and the noise trailing stop are wide, so measuring them correctly changes little.
