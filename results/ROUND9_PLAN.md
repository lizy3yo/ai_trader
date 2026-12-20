# Round 9 plan (written 2026-11-30, before any result)

Non-stop search; scope GOLD, 7 FX majors, BTC, ETH (+ silver as a metal for B: "etc"). Common rules as round 8.

## A. Multi-lookback trend ensemble on GOLD, BTC, ETH (built on the two edges that pass: gold and crypto trend)
Professional trend funds spread one edge over many lookbacks. Components: Keltner breakout, longs only - buy at the next
bar's open after a close above EMA(n) + 2 x ATR(n); exit at the next open after a close below EMA(n); backup stop 3 x ATR(n)
(the crypto bot's rule). n in {12, 24, 48, 96} on 1-hour and 4-hour bars = 8 components per market, each risking 1/8 of the
2% (R = profit / the 3-ATR stop distance; $ = R x $33 / 8). XM spreads + swaps.
Compared with the current bots on the same markets (gold trend 360-hour breakout, BTC / ETH Keltner 4h; their bot-backtest
trades in `data/backtests/` at $33 a trade). Pass (portfolio of the 3 markets): the ensemble's monthly Sharpe is higher than
the 3 bots' in 2017-22 AND 2023-24, and its dollars a month at the bots' worst drawdown (scaled to equal drawdown) are higher
in both; then 2025-26 is shown and must agree.

## B. Gold / silver ratio mean reversion (daily, equal-dollar legs)
Daily at the 10:00-11:00 New York hourly close: z = (log(gold/silver) - its L-day mean) / its L-day sd. |z| >= zk -> sell
the rich metal, buy the cheap one (equal dollars); exit when z crosses 0 or after 40 days; stop when |z| >= 3.5. Both legs pay
spread and swaps. R = profit / the stop distance in ratio terms. zk in {1.5, 2.0, 2.5} x L in {60, 120} = 6 configs.
Gate: BUILD 2017-22 >= 30 trades, average >= +0.10R, per-trade t >= 3; CHECK average > 0; EXAM average > 0, t >= 1.5.

## C. Machine learning on 4-hour bars (walk-forward, one model for the 10 markets)
Features at each 4-hour close (scaled by ATR(14)): moves over 1/3/6/12/24/48 bars; distance to EMA 20/50/200; RSI(14);
Bollinger %b; place in the 20-bar channel; ATR(14)/ATR(100); hour; weekday; group (FX / gold / crypto).
Label: the move from the next open to 6 bars later is up. Model fixed: HistGradientBoosting (depth 3, learning rate 0.05,
300 trees, min leaf 200, L2 1). Each year 2019-2026 is predicted by a model trained only on bars before 1 January of that
year (from 2017). Trade at the next open when P(up) >= p (long) or <= 1 - p (short); hold 6 bars, stop 2 x ATR; one position
per market. p in {0.55, 0.60} = 2 configs x 10 markets + pooled = 22 tests.
Gates: G1 on 2019-22 (the first predicted years): >= 250 trades, average >= +0.05R, per-day t >= 3, >= 3 of 4 years up;
G2 CHECK 2023-24 average >= +0.03R, t >= 1.5; G3 EXAM 2025-26 average > +0.03R, t >= 2, half the months up.

Tool: `tools/round9.py` -> `results/round9/results.txt`.

## Result (2026-11-30, `results/round9/results.txt`): FAILED, 0 pass
- A trend ensemble: worse than the current bots. Portfolio 2017-22 $15.5 a month (Sharpe 0.15, worst drop -$5,146) vs the bots
  $96.5 (Sharpe 1.52, -$393); 2023-24 $90 (1.17) vs $102 (1.66). All 1-hour components lose; on gold every lookback is
  about 0 or negative in 2017-22; only the 4-hour crypto components earn (+0.41 to +1.79R a trade, more with longer
  lookbacks) = the edge the Keltner bots already trade. 2025-26 not shown for the portfolio.
- B gold / silver ratio: loses in 2017-22 (t -0.95 to -1.41). Design flaw noted: the stop distance (3.5 - |z|) gets tiny
  when the signal fires near 3.5, so the R values are unstable (-3 to -13R averages); the sign is what counts here.
- C ML on 4-hour bars: 0 of 22; pooled 2019-22 -0.07R (p 0.55) and +0.03R t 0.7 (p 0.60, 692 trades).
