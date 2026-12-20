# Round 25 plan (written 2026-11-30, before any result)

Own design, no questions. Rounds 22-24 failed.

Analytic note first (no backtest needed): FX CARRY is dead on XM. From XM's own swap table (long and short swap of each
major), the broker keeps 1.0-3.2% a year on EACH side (EURUSD 1.05%, GBPUSD 1.04%, AUDUSD 1.31%, NZDUSD 1.25%, USDJPY 3.16%,
USDCHF 1.99%, USDCAD 1.00%); the G10 carry premium is ~2-4% a year at ~9% volatility, so after the markup and spreads a
carry basket has a Sharpe near 0.1 (t ~0.3 over 6 years). FX value (5-year reversal) holds positions for a year: same problem.

## A. Crypto volume ignition (BTCUSD + ETHUSD, 4-hour bars)
Crypto trends start with bursts of buying (liquidation cascades, FOMO); XM's tick volume (price updates per bar) rises with
them. The live Keltner bot enters on a band break; this enters on the burst itself, so it can catch moves at different
times. The Bollinger + Force Index find (volume-based exit) shows tick volume carries information in crypto.
- A1: buy at the next open after a bar with tick volume > 2 x its average of the previous 50 bars, close > open, close in
  the top 25% of the bar's range, bar range > 1 x ATR(24), and close > EMA(24). Exit at the next open after a close below
  EMA(24); backup stop 3 x ATR(24). One trade at a time per coin.
- A2: volume > 3 x average, close > open, close > EMA(24) (no range rules); same exits.
Costs: XM spread floor, buy the ask, XM long swaps every night. R = profit / (3 x ATR). $ = R x $33.

Pass (each variant, BTC + ETH pooled) - ALL of:
1. BUILD 2017-22: >= 60 trades, average >= +0.20R, monthly t >= 2.0, both coins > 0, and the average beats >= 95% of 200 draws
   of random entries (same number per coin, random 4-hour bars with close > EMA(24), same exits).
2. Added to the live Keltner bots, at the Keltner bots' worst drawdown: more $ a month than the Keltner bots alone in BUILD
   AND CHECK 2023-24; CHECK average > 0.
3. EXAM 2025-26 (shown only if 1-2 pass): average > 0, and the combination again beats the Keltner bots alone at equal drawdown.
Lot check at $1,650 for any pass. Tool: `tools/round25.py` -> `results/round25/results.txt`.

## Result (2026-11-30, `results/round25/results.txt`): 0 of 2 pass
- A1 (volume > 2x, strong close, wide bar): 57 trades +0.68R in 2017-22 but monthly t 1.88 and it beats only 88% of random
  entries; random long entries above EMA(24) with the same exit already make +0.33R (that is the crypto trend edge itself).
  Added to the Keltner bots: $89.6 vs $82.9 a month at equal drop in 2017-22, but $61.4 vs $75.1 in 2023-24 -> fail.
- A2 (volume > 3x): 22 trades +0.35R, no better than random (55%) -> fail.
- Carry: dead on XM by the swap markup (see the analytic note above); not backtested.
