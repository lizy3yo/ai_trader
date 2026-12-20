# Adaptive strategy picker: "tailored to the present", tested honestly (written 2026-11-28, before any result)

User: "generate more strategies specially for gold and 7 major pairs and also etc ... create me a concrete strategy ...
dont stop ... tailor it accurately so that it can be used in the present".

The honest way to tailor to the present is to re-tune on the RECENT past and then trade the NEXT period blind, again
and again (walk-forward). The single-split tailoring of 2026-11-28 (`results/TAILOR_PLAN.md`) made $239/mo on the past
and $46/mo on unseen data; this plan tests whether re-picking every quarter from a library of standard rules keeps up.
Everything below is fixed before any result is seen. Every quarter from 2019 Q1 to 2026 Q4 is traded blind.

## Library (each rule long-only or short-only = separate entries; signals on completed bars, entry at next open)
Bars: 1-hour, 4-hour and daily (day ends 17:00 New York), from XM 1-minute data. ATR = ATR(14) of that timeframe.
- F1 Donchian breakout: close > highest high of the prior N bars, N = 20 / 50 / 100; exit: close < lowest low of the
  prior N/2 bars; stop 2.5 ATR.
- F2 EMA cross: EMA fast crosses above EMA slow, (10,40) / (20,100) / (50,200); exit: cross back; stop 3 ATR.
- F3 Keltner breakout: close > EMA(L) + k ATR, L = 20 / 50, k = 1.5 / 2.5; exit: close < EMA(L); stop 2 ATR.
- F4 Trend dip: close > EMA200 and RSI(2) < 5 / 15; exit: RSI(2) > 70; stop 3 ATR; out after 20 bars.
- F5 Band reversion: close < Bollinger(20, 2 / 2.5) lower band; exit: close > the 20-bar mean; stop 2.5 ATR; 50 bars.
- F6 Momentum turn: N-bar rate of change crosses above 0, N = 50 / 100 / 200; exit: crosses back; stop 3 ATR.
Shorts mirror. 17 rules x 2 sides x 3 timeframes = 102 entries per market. All trades: out after 300 bars at most;
one open trade per entry per market. Costs as always: recorded spread (buy at ask, short exits pay it), XM's current swap
for every 17:00 NY rollover held (FX / gold Wed x3, indices Fri x3, crypto daily; non-FX scaled to the price then).
R = profit / stop distance; a $500 account risks $10 a trade.

## Markets
GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD (the user's focus), plus BTCUSD, ETHUSD, US500, US100, US30,
US2000, GER40, UK100, FRA40, EU50, JP225, HK50, AUS200, CA60 (22).

## Picker (the strategy itself; default fixed now)
At each quarter start: for every market and library entry, take the trades that ENTERED and CLOSED in the past 24
months; score = mean R x sqrt(trades) (a t-score). Eligible: >= 15 trades and score >= 2.0. Pick the top 2 eligible
entries per market (none if nothing is eligible). Trade them all quarter (each trade that enters in the quarter counts,
to its natural exit). Re-pick next quarter.
Sensitivity (reported, not used to judge): lookback 12 / 36 months, top 1 / 3, score bar 1.5 / 2.5.

## Pass
Stitched blind result 2019-2026, all markets pooled: per-day t >= 3; positive in 2019-22, 2023-24 and 2025-26;
positive with double spread; and better than RANDOM picking (the same number of picks per market per quarter drawn at
random from all library entries; 20 seeds) in each of the three periods - otherwise the "tailoring" adds nothing.
Also reported: gold alone, the 7 FX majors alone, trades per month, $ per month at $10 risk, worst month, worst drop.
If it passes, the picks for 2026 Q4 / 2027 Q1 (using data up to now) are the concrete strategy to demo-trade.
Known bias: the library rules are standard and were chosen knowing that trend rules have worked on gold.
Known limit: swaps are today's XM swaps for all years (FX interest rates were different before 2022).

## Result (2026-11-28, `results/adaptive.txt`): FAILED
Blind 2019-2026, 22 markets, about 25 picks a quarter: 6,760 trades, +0.019R a trade, t 0.6 (2019-22 -0.002, 2023-24
+0.071, 2025-26 -0.006), double spread -0.060R. It beats random picking (-0.078R) but does not make money: what won in the
last 2 years mostly stops winning. Gold alone +0.097R t 1.0, the 7 majors +0.052R t 0.8. Sensitivity: every setting
between -0.04R and +0.04R. The whole library unpicked: -0.071R.
