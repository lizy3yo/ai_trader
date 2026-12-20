# Hunt batch 2 plan (2026-11-26), written before testing

Costs: XM Standard on XM markets; ETFs 5 bp per side (Yahoo daily, dividends in); stocks 0.10% per side.
Investing pass bar: better Sharpe AND smaller worst drop than SPY, CAGR within 1%/yr. Trading pass bar unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | 52-week high (gH4QPEGD_0g) | close = highest close of 250 days -> buy next open; sell next open after RSI(2) > 99 or after 75 days; one position per stock | 54 US stocks, SPY, QQQ; vs random entries with the same holds |
| 2 | Parabolic SAR + EMA200 (fQoxfGzRsSA) | PSAR(0.02, 0.2) flips below price while close > EMA200 -> long next open; fixed stop/target 13%/1% (video's max win rate) and 9%/10% (video's pick) | BTC M5 (2025-11+), M15, H1 2016+ + 10 other markets H1 (in R with the same %) |
| 3a | Turn of the month (a-D-qbFkOeQ) | SPY: buy last close of the month, sell first close of the new month; variant: last 5 + first 3 days | SPY 1993-2026 |
| 3b | Fabian timing (same) | weekly: hold SPY while SPY, DIA and XLU are all above their 39-week SMA; sell when 2+ are below | 1999-2026 |
| 3c | Meb Faber momentum (same) | monthly: SPY, TLT, GLD each held when its 3-month SMA > 10-month SMA, equal split among active, cash otherwise | 2005-2026 |
| 4 | Portfolios (FYCmh00SHGA) | yearly rebalance: 60/40 (VTI/IEF), 75/25 (VTI/IEF), 90/10 (SPY/SHY), All-Weather (VTI 30, TLT 40, IEF 15, GLD 7.5, DBC 7.5), Permanent (VTI, TLT, GLD, BIL 25 each), Golden Butterfly (SPY, IWM, TLT, SHY, GLD 20 each) | common window 2007-2026 vs SPY |
| 5 | Oliver Velez 20 MA (wSF9XsznGak) | SMA20 rising (moved > 0.1 avg candle over 3 bars), SMA20-SMA200 within 1.5 avg candles, close within 1 avg candle of SMA20; red candle -> buy stop at its high (valid 3 bars), stop its low, 1:1; 09:30-16:00 NY, flat 16:00, max 2 a day; mirror shorts | US100 M15 (video market) + 10 markets M15 |
| 6 | Asian range breakout (F8iJURzgOKg) | range 17:00-19:59 NY; break 20:00-02:59 NY by stop order; stop other side; 1:1 and 1:3; flat 03:00 | 7 FX majors + GOLD H1 2016+ |
| - | First-candle fade (9_BOIQjvhAM), Wyckoff spring (O5E3d3iAWQo), two-candle NY open (w6BHGST4bAk) | duplicates of tested families (their own tests lose or have 16 trades) | not re-tested |
| - | Simple futures 90%+ (_V6L81731hI) | not testable: discretionary, no backtest shown | - |
