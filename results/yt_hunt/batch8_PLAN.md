# Hunt batch 8 plan (2026-11-26), written before testing

Rules extracted by two read-only helpers (quotes + timestamps). Costs XM Standard; pass bar unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Fractal breakout + 200 MA (f5ZW47Wlaek, TRADING RUSH) | Williams fractals (2 bars each side, confirmed 2 bars later). Long: close above the latest unused up-fractal high while close > EMA200 and the fractal candle also closed above EMA200 -> long next open; stop under the latest down-fractal low; target 1.5R (checks 1R, 2R). Mirror short. Timeframe not stated ("forex day trading") -> M15 and H1 | 11 markets M15, H1 |
| 2 | Power of Stocks 5 EMA alert candle (shd6ppFh-fI, Ayudroker) | audio garbled; rule = the widely published version (assumption, flagged): short (M5): alert candle = whole candle above EMA5 (low > EMA5), a newer alert replaces it; sell stop at the alert low on a later bar; stop = alert high; target 3R. Long (M15): alert candle wholly below EMA5, buy stop at its high, stop at its low, 3R. Entries 09:30-15:00 NY, flat 15:55 NY | US500, US100 (index like Nifty) + 11 markets |
| - | Wccqx7UjS_8 | duplicate: London (Asian-range) breakout, tested in hunt batch 1 (fails); the video's own real-cost test also loses (-6.1%, PF 0.98) | - |
| - | PO_4rIQtF1I | duplicate: Donchian / Turtle breakout family (tested in earlier rounds); the video's own minute-checked test loses 38-58% | - |
| - | VnYanEk2PWs | duplicate: MACD + 200 EMA (1-min) | - |
| - | O8D7K01Px0w | duplicate: MACD + 200 EMA; video's own test -4.5% (PF 0.97) | - |
| - | fB9KSZC4XdM | duplicate: false-breakout fade (Turtle Soup / Wyckoff spring) + RSI 50 | - |
| - | sUcvpDSsQz0 | duplicate: Donchian 20 breakout (2.5 ATR stop, 2R) | - |
| - | j9M7XcruwoQ | not testable: Indian equity / debt / gold INR series not available (static-weight family) | - |
| - | CFZUA0-JEbQ | not testable: Indian debt and INR series not available (static-weight family) | - |
