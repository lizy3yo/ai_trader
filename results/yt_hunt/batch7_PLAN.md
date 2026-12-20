# Hunt batch 7 plan (2026-11-26), written before testing

Rules extracted by two read-only helpers (quotes + timestamps), checked against the transcripts where unclear.
Costs: XM Standard on XM markets (spread + swaps); ETFs 5 bp per side; XM stock CFDs 10 bp per side (swaps and dividends
ignored on both the strategy and its benchmark). Pass bars unchanged (trading: t >= 3, beats coin by 0.02R, > half of markets
positive, both halves positive; investing/portfolio: better Sharpe AND smaller worst drop than the benchmark AND CAGR within 1%/yr).

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | EMA 10/34 + momentum (3fJviYYwibU, Trading Test Lab / Trader DNA) | short: EMA10 < EMA34; Momentum(10) (close - close 10 bars ago) pops above 0 and then closes back below 0 -> short next open, if during that pop Momentum(34) stayed < 0 and price came within 0.25 ATR of EMA34, and the signal close is below both EMAs (mirror long). Stop: highest high of the last 10 bars (the swing), target 2R. Entries 09:35-15:30 NY, one trade a day, flat 15:55 NY. Timeframe not stated -> M1 and M5 | US100 M1 (2026-07 -> 11) and M5 (2025-06+); 11 markets M5 |
| 2 | All-Weather portfolio (5fnRfgDgcHI, The Honest Backtest) | 40% TLT, 30% SPY, 15% IEF, 7.5% GLD, 7.5% DBC, rebalanced on the first trading day of each year (check: quarterly) | 2006-03 -> 2026-11 vs SPY |
| 3 | Bollinger 200/4 breakout on stocks (LX1dEz_ax7Q, Rayner Teo / Radge) | stock closes above BB(200, 4 sd) -> buy next open; exit after a close below BB(200, 0.5 sd) lower band -> next open. New buys only while the index (US500) closes above its 300-day SMA. 10 slots x 10% of current equity; more signals than slots -> highest 300-day rate of change. Video: Russell 1000 1995-2021; here the 54 US stocks with XM data 2012-2026 (survivors only), so the benchmark is equal-weight buy-and-hold of the same 54 (yearly rebalance), SPY shown too | data/stocks (XM D1) |
| 4 | 1-min Fibonacci 0.618 scalp (2GAAK_JhNW0, The Moving Average) | pivots 3 bars each side. When a new swing high is confirmed that is above the previous swing high (a close broke it), with a higher swing low in between: buy limit at high - 0.618 x (high - that low), stop 0.1 ATR under the low, target the swing high (1 : 1.6); valid 60 bars, cancelled if the target trades first. Mirror short. Signals 03:00-16:59 NY (London open -> NY close) | EURUSD M1 (video) + 10 markets M1; 11 markets M5 |
| 5 | 1-min Ichimoku + Hull (iHHEL_x5g1k, Trading Camp) | close crosses above the Ichimoku cloud top (9/26/52, displaced 26), Hull MA(180) (Hull Suite 60 x 3) rising vs 2 bars ago and close above it -> long next open (mirror short); stop at the lowest low of the last 10 bars; target 1.5R | 10 markets M1 + 11 markets M5 |
| 6 | Wyckoff spring / upthrust (0tU2gfUhPN4, Profectus AI) | 20-bar range H/L, consolidation if \|open 20 bars ago - last close\| < 0.5 x range. A later bar trades below L -> buy stop at the highest high of the 5 bars before it (from the next bar), cancelled if price trades below L - 0.1 x range or after 20 bars; stop 0.3% of price, target 4x (1.2%) on GBPUSD; elsewhere the same multiple of median H1 ATR. Mirror (above H -> sell stop at the 5-bar low) | GBPUSD H1 (video) + 11 markets H1, H4 |
| - | FC1nbtIp-jM | duplicate: MACD cross + 200 EMA family (adds a Parabolic SAR side filter; exits not specified) | - |
| - | dRrNRc_aUS4 | duplicate: RSI(2) mean reversion on indexes (30/70 crosses, 2 ATR stop) | - |
| - | pdPUxxqg9aQ | duplicate: first-candle / opening-range re-break family; no stop or target given (paid course) | - |
| - | k3pUVQMHsP8 | not testable: Indian single-stock universe with market caps (no data); no results quoted | - |

## Addendum (2026-11-26, written before running): Rayner Teo rule on the S&P 500
User approved downloading the current S&P 500 members (yfinance, adjusted daily prices 1994-2026, 45 MB, data/sp500/prices.pkl).
Same rule as #3. Regime filter: SPY (adjusted) above its 300-day SMA (stand-in for the Russell 1000). Costs 10 bp per side.
Universe = TODAY's members (survivorship bias: flatters every stock strategy), so the pass benchmark is equal-weight
buy-and-hold of the same 503 stocks (yearly rebalance, same costs); SPY shown for reference. Period 1995-2026.
Pass = the investing bar vs that benchmark AND both halves (1995-2010, 2011-2026) better on Sharpe.
Checks if it passes: costs x2, 5 and 20 slots, no regime filter, start 2000.
