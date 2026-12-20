# Hunt batch 1 plan (2026-11-26), written before testing

Costs: XM Standard (recorded spread or today's, whichever is wider; swaps) on the 11-market universe; ETF tests
(SPY/QQQ/VTI/VXUS/BND, Yahoo daily with dividends) pay 5 basis points per side. Signals on the close, fills at
the next open unless the video says "at the close" (ETF only). Pass bar unchanged (t >= 3, beats coin, most
markets, both halves; investing: better Sharpe AND smaller worst drop than SPY with CAGR within 1%/yr).

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Williams %R pullback (4FVSFume6TE) | %R(14) crosses up through -90, close > SMA100 -> long next open; stop 2 x ATR(14, simple) below the fill; exit after 21 bars; one at a time | 11 markets D1 + QQQ |
| 2 | QS deep pullback (eV8YhMUpk3Q) | close = 15-day closing low AND 1-day return = lowest of 10 days AND close > SMA200 -> buy; sell when close > yesterday's high | SPY at the close (as video), 11 markets D1 next open |
| 3 | TradBuilder trend (JTyhFfWwhZE) | Not testable: transcript garbled (Hindi/English), Nifty options data | - |
| 4 | London breakout (JV8OATzSU_I) | range = 6 H1 bars before the London open (21:00-02:59 NY); first break 03:00-10:59 NY by a stop order at the range edge; stop = other side; target 2R; flat 11:00 NY; skip if range > 2 x ATR(100) | 7 FX majors + GOLD H1, 2016+ |
| 5 | Monday dip (Kusoick5r0s) | Monday 4h bar closes above the previous bar's close while below EMA50 -> buy next open; +1% target; exit at Friday's last bar; variant 2% stop | US500, US100, GOLD, BTC, 7 FX H4 |
| 6 | Sell in May (dMOwMyfYIdA) | hold SPY Nov-Apr (buy last close of Oct, sell last close of Apr), cash otherwise; 5 bp per order | SPY 1993-2026 vs buy-and-hold |
| 7 | 9 AM VWAP scalp (9KMY1v9nA7M) | session VWAP from 09:30 NY (tick volume) +-1 SD; after price closes beyond -1 SD, the next close back above the latest bearish 3-candle gap -> long next open (mirror short); stop 25 pts, target 100 pts; 09:30-12:00 NY; max 3 trades/day; flat 16:00 | US100 M1 (Aug-Nov 2026), M5 (2025-06+) |
| 8 | 3-candle momentum (2WSUCP-m6wA) | 3 bullish 8h candles in a row, close > EMA200 and EMA200 rising -> long next open; exit next open after RVGI(10) crosses below 0; no stop | BTC, ETH 8h (from H1) |
| 9 | SPY z-score (7G8HOUttqIw) | z = (close - SMA5) / std5 < -1 -> buy next open; exit next open after z >= 0 (exit not given) | SPY, US500 D1 |
| 10 | 3-fund portfolio (XGD4AULgeTU) | 50% VTI / 30% BND / 20% VXUS, rebalanced each January, dividends in | 2011-2026 vs SPY |
