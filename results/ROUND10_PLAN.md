# Round 10 plan (written 2026-11-30, before any result) - portfolio construction on the in-scope bots

Non-stop search; scope gold / majors / BTC / ETH. The in-scope bots that pass are the gold trend breakout, BTC Keltner and
ETH Keltner (their bot-backtest trades: `data/backtests/config.csv`, `config_btc_keltner.csv`, `config_eth_keltner.csv`;
R = profit / intended risk; base = a fixed $33 a trade, 2% of $1,650). Risk overlays are the standard way desks raise
dollars a month at the same drawdown. Each overlay only changes the SIZE of trades the bots already take:
- O1 volatility targeting: risk x clip(median 20-day volatility of the last year / current 20-day volatility, 0.5, 2),
  per market, past data only (daily closes from the 1-minute data).
- O2 equity-curve filter: take a bot's trade only if that bot's cumulative R (all its earlier CLOSED trades, taken or not)
  is at or above its 20-trade moving average.
- O3 inverse-volatility allocation: each bot's risk x (1 / sd of its last 30 closed trades' R), scaled so the three
  weights average 1.
- O4 drawdown brake: half risk while the 3-bot portfolio is more than $165 (10% of $1,650) below its peak.
Pass (3-bot portfolio, monthly dollars): Sharpe above the base AND dollars a month at the base's worst drawdown (overlay
scaled to the same drawdown) above the base, in 2017-22 and 2023-24; then 2025-26 is shown and must agree.
Tool: `tools/round10.py` -> `results/round10/results.txt`.

## Result (2026-11-30, `results/round10/results.txt`): FAILED, 0 of 4
Base (gold trend + BTC / ETH Keltner, $33 a trade): $96.5 a month 2017-22 (Sharpe 1.52, worst drop -$393), $101.8 2023-24
(1.66, -$347). Vol targeting earns more but only by risking more (Sharpe 1.38 / 1.45, at equal drop $106 / $106 - fails
2023-24 Sharpe); equity-curve filter worse; inverse-vol allocation mixed; drawdown brake closest (2017-22 drop -$296, at
equal drop $123 a month but Sharpe 1.49 < 1.52; 2023-24 Sharpe 1.73 but $93 < $102 at equal drop). Fixed 2% stays.
