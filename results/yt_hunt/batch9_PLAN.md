# Hunt batch 9 plan (2026-11-26), written before testing

Rules extracted by two read-only helpers (quotes + timestamps). Costs XM Standard; pass bar unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | VWAP + 600 EMA + Williams Alligator (BlfuQ1GmtWw, Trade Pro) | trend: close above EMA600 on M5 (= EMA3000 on M1) -> longs only (mirror). Setup: a bar's low touched the daily VWAP within the last 15 bars while the Alligator (SMMA on hl2: jaw 13/8, teeth 8/5, lips 5/3, as plotted) was reverse-aligned (lips < teeth < jaw). Trigger: first close above the plotted teeth -> long next open; stop at the lowest low of the last 15 bars; target 2R. Video ran 3-min -> M1 and M5 | EURUSD + GBPUSD (video) and 11 markets, M1 + M5 |
| 2 | ADX trend swing (rq1wFHNfCZs, Altcoin Pinoy; audio garbled, exits not spoken) | long: close > close 30 bars ago, ADX(14) > 50, close > SMA200 -> long next open (mirror short). Exits not given -> (a) opposite signal with a 3 ATR stop, (b) close back across SMA200 with a 3 ATR stop | BTC H1 (video) + 11 markets H1 |
| 3 | "Hidden trend filter" RSI (-f4D_rf64xM, Backtested FX re-testing RSI Pro) | RSI(14) and its EMA(50) both above 50 and RSI crosses above the EMA; a bullish engulfing (body engulfs body, opposite colour) on that bar or within 3 bars while the conditions hold -> long next open (mirror). Stop 0.1 ATR beyond the 5-bar low; target 2R. Video's own result: 238 trades, 31.9% win, -20.7% (our check of the engine) | EURUSD H1 (video) + 11 markets H1 |
| 4 | Gold H4 swing breakout (B60b_zN-3nE, Transparent Fx Academy) | swing high = pivot with 12 bars left / 8 right; once price has fallen >= 0.65% of the previous day's open below it, buy stop at the swing high; stop 0.5% of that daily open; target 6R; stop to entry at +1R. Mirror at swing lows. Latest swing per side, each traded once; trades may overlap (each walked on its own; also shown grouped by day). Other markets: the % distances scaled by their median daily ATR% vs gold's | GOLD H4 (video) + 10 markets H4 |
| - | SmNDORcmGgo | duplicate: SMC/ICT session sweep + inverse FVG (no stats shown) | - |
| - | vuEevqmQHOc | duplicate: SMC/ICT sweep + BOS/IFVG (TJR); the video's own test loses (-31R, PF 0.89) | - |
| - | yUVWTGjakrk | duplicate: Donchian 20/10 breakout with SMA50 + volume filters, on Indian ETFs (no data) | - |
| - | uUouYUUbfCc | duplicate: first-5-minute zone + break-and-retest (one week shown, discretionary confirmation) | - |
| - | GJPLOGCC7t4 | not testable: options wheel on single stocks (needs options chains) | - |
| - | e68P0XPzVpg | not testable: rules shown only on screen; author reports a loss | - |
