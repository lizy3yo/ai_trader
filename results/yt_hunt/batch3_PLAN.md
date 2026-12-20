# Hunt batch 3 plan (2026-11-26), written before testing

Costs: XM Standard on XM markets; ETFs 5 bp per side. Pass bars unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | ADX/DMI binary (PGX-BznIm7s) | +DI crosses above -DI, ADX(14) > 20, close > EMA150 -> long next open, exit at the close 3 bars later (mirror short). Judge: win rate vs 55.6% (binary break-even at 80% payout) and CFD result in R (1 ATR unit) | 11 markets M1 (Aug-Nov 2026), M5, M15 |
| 2 | UT Bot + Donchian ribbon (of6vtldEeYY) | UT Bot (key 3, ATR 5) buy signal; within 10 bars the Donchian Trend Ribbon (20) all green -> long next open; stop under the UT-signal candle; target 2R; first signal per UT phase only (mirror short). "Buy Sell Wait" line left out (closed script) | 11 markets M1, M5, M15 |
| 3 | RSI-adaptive T3 + Squeeze (GX3kMJI3PgU) | APPROXIMATE T3: length = 5 + 45 x RSI(14)/100 (formula not given in the video), T3 vfactor 0.7, rising/falling; LazyBear Squeeze Momentum (BB 27/2, KC 20/1.5): squeeze released this bar or the last 3; histogram rising and on the trade side -> always-in, reverse on the opposite signal | BTC M30 2024-01 -> 2026-11 + 10 markets M30 |
| 4 | Markowitz (yJAKpqx0kvg) | walk-forward: every January, long-only max-Sharpe weights (rf 4%) from the previous 3 years of daily returns of QQQ, SPY, GLD, VNQ, TLT; also capped at 35%; hold for the year | 2008-2026 vs SPY, 60/40 (SPY/TLT), equal weight |
| 5 | ATR candle (r-0gpBTHAKo) | 1h candle range >= 1.5 x ATR(14) -> trade its colour at the next open; stop 1 ATR, target 2 ATR; one at a time | BTC H1 2016+ and 10 markets |
| - | hcEvf6KbCiI, E3McKlAp3qk, beR-tlTtiQg, -9A8qZpEPac | duplicates of tested families (SuperTrend, opening range + order blocks, break-and-retest, RSI pullback) | not re-tested |
| - | xA4hvyLAg5c | not testable: the strategy is never described | - |
