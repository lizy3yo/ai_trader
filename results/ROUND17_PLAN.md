# Round 17 plan (written 2026-11-30, before any result)

Non-stop search, no questions (user). Scope: GOLD, 7 FX majors, BTC, ETH.

## A. Dollar-trend filter on the gold trend bot (longs only)
Gold usually moves against the dollar. Synthetic dollar index from XM 1-hour closes (ICE weights, SEK left out):
DXY = EURUSD^-0.576 x USDJPY^0.136 x GBPUSD^-0.119 x USDCAD^0.091 x USDCHF^0.036, daily closes on the New York date.
Skip a gold-bot entry when the last daily DXY close before the entry is ABOVE its EMA(n) (dollar uptrend).
n in {20, 50, 100} = 3 configs. Trades = the gold bot's backtest (`data/backtests/config.csv`, $33 a trade).
Pass: the filtered bot has a higher average R per trade AND more dollars a month at equal worst drawdown than the
unfiltered bot in BUILD 2017-22 AND CHECK 2023-24; then EXAM 2025-26 is shown and must agree on average R per trade.

## B. Weekend-gap fade on gold and the 7 majors
Friday close = the last minute before the weekend break. Wait 30 minutes after the Sunday reopen (wide spreads), then
gap g = that minute's open - Friday close. If |g| >= k x ATR(14 daily): trade AGAINST the gap at that minute's open;
target = the Friday close (gap filled); stop distance = max(|g|, 0.25 x ATR) from the entry; exit by Monday 12:00
New York at the latest (no rollover is crossed, so no swap). R = profit / stop distance; $ = R x $33. XM 1-minute bars
with the XM spread floor (recorded Sunday spreads used where wider), minute-open fills, longs buy the ask, stop first.
k in {0.10, 0.25, 0.50} = 3 configs x 8 markets + pooled.
Gates (pooled): BUILD 2017-22 >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years up; CHECK 2023-24 >=
+0.03R, t >= 1.5; EXAM 2025-26 > +0.03R, t >= 2, >= half the months up.

EXAM is shown only for what passes BUILD and CHECK. Any pass gets the lot-size check at $1,650.
Tool: `tools/round17.py` -> `results/round17/results.txt`.

## Result (2026-11-30, `results/round17/results.txt`): FAILED, 0 pass
- A dollar-trend filter on the gold bot: 0 of 3. It raises the average trade a little (+0.26 -> +0.28 to +0.33R in BUILD)
  but cuts 30-46% of trades, so dollars a month fall ($12.2 -> $8-9 in BUILD, $23.3 -> $12-19 in CHECK). EMA20 cleared
  BUILD only.
- B weekend-gap fade on gold and the majors: 0 of 3. BUILD pooled -0.13R (k 0.10 / 0.25); k 0.50 +0.08R on only 79
  trades (t 0.7) and -0.25R in CHECK. Weekend gaps on XM FX do not fill reliably; gold is about flat.
