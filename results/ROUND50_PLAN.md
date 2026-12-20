# Round 50 plan (written 2026-12-01, before any result): a bear-market guard for the gold bot

Round 47 showed the gold bot earns mostly by being long gold during a long rally. The danger is a long gold decline.
The bot's own backtest covers 2013-2016 (the 2013-15 gold bear market, before the research periods) as well as 2017-26.
Idea: take the gold bot's trades only while gold's previous daily close is above its 200-day average (a classic slow
bear filter). Risk overlays tested before (round 10: volatility targeting, equity-curve trading, drawdown brake) did
not include a 200-day filter. Own design, no questions.

## Data
- Trades: the gold bot's own backtest (`data/backtests/config.csv`, mode = backtest, R = profit / risk), 2013-2026.
- Filter: daily closes from `data/gold_h1.csv` (server time; real hourly data from 2013-06): the last hourly close of
  each server day; 200-day simple average of those closes; a trade is kept if the latest completed day's close before
  its open time is above the average. $ = R x $33.

## Pass
1. 2013-16 (bear-market stress test): kept trades' $/month >= all trades' $/month AND worst drop smaller.
2. 2017-26 (2017-22, 2023-24, 2025-26 together): $/month at equal worst drop >= all trades', and the filter keeps >= 80%
   of the all-trades $/month.
Shown per period: trades kept, average R, $/month, worst drop, and how many removed trades were winners.
Tool: `tools/round50.py` -> `results/round50/results.txt`.

## Result (2026-12-01, `results/round50/results.txt`): fail - and the gold bot already copes with a bear market
- 2013-16 (gold bear market and chop): the bot alone 45 trades, +0.01R, ~$0 a month, worst drop -$267; with the 200-day
  guard 21 trades, -0.15R, -$2 a month (drop -$169). The guard removed 24 trades worth +3.7R -> worse.
- 2017-26: guard keeps 151 of 185 trades, $17.4 -> $14.9 a month, drop -$376 -> -$305 (at equal drop $18.3) - a small
  smoothing, but it costs money in 2025-26 ($27.7 -> $22.2).
- Useful fact for the user: through the 2013-15 gold bear the bot broke about even (its EMA400 trend filter and long-only
  rule already keep it mostly out), so a gold decline is expected to stall it rather than wipe it out.
Status: FAILED (no guard added). Live bots NOT changed.
