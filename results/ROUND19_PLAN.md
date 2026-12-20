# Round 19 plan (written 2026-11-30, before any result)

Non-stop search, no questions (user). Scope: GOLD, 7 FX majors, BTC, ETH.
Replicate the two passed daily dip-buyer rules, UNCHANGED, on the in-scope markets (they were only ever run on indices).

Rules (from `config_us500_rsi2.yaml` and `config_jp225_pullback.yaml`):
- D1 "S&P dip-buyer": buy when RSI(2) < 15; exit when close > 3-day average, or RSI(2) > 70, or after 10 days; disaster
  stop 3 x ATR(14); no trend filter.
- D2 "Japan pullback": buy when RSI(3) < 10 and close > EMA(200); exit when close > SMA(5), or after 20 days; disaster stop
  3 x ATR(14).
Direction: long only on GOLD, BTC, ETH (as the originals). FX pairs have no natural long side, so they trade both
mirrors (D1: RSI(2) > 85 -> short, exit close < 3-day average or RSI(2) < 30; D2: RSI(3) > 90 below EMA 200 -> short,
exit close < SMA 5).
Mechanics: signals on XM daily bars (server day = 17:00 New York close). To avoid the wide rollover spread, every fill is
at the open of the 1-hour bar ONE hour after the daily open (server 01:00), with the XM spread floor (longs buy the ask);
the disaster stop is checked on 1-hour bars (stop first). Swaps at XM rates every night held (crypto every night).
R = profit / stop distance; $ = R x $33. One trade at a time per market.

Gates (pooled 10 markets, per rule): BUILD 2017-22 >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years up;
CHECK 2023-24 >= +0.03R, t >= 1.5; EXAM 2025-26 > +0.03R, t >= 2, >= half the months up.
Single-market pass (20 tests, so stricter): BUILD >= 100 trades, average >= +0.10R, per-trade t >= 2.5, >= 4 of 6 years
up; CHECK >= +0.05R, t >= 1; EXAM > +0.03R, t >= 1.5, >= half the months up.
EXAM only after BUILD + CHECK. Any pass gets the lot-size check at $1,650.
Tool: `tools/round19.py` -> `results/round19/results.txt`.

## Result (2026-11-30, `results/round19/results.txt`): FAILED, 0 pass
- D1 S&P RSI(2) dip-buyer on the 10 markets: BUILD pooled about -0.03R a trade; gold -0.04R, BTC -0.07R, ETH -0.11R,
  FX -0.04 to +0.01R. CHECK about 0 (EURUSD / GBPUSD +0.05R).
- D2 Japan RSI(3) pullback: BUILD pooled +0.02R on 165 trades (t 0.7), CHECK -0.07R.
- No single market clears its gate. The dip-buyers work on stock indices (steady upward drift + overnight reversal),
  not on gold, FX or crypto.
