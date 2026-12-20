# Hunt batch 16 plan (2026-11-26), written before testing - final batch

Short transcripts read directly, long ones by a read-only helper. Costs XM Standard; pass bar unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Weekly swing failure pattern (pmiSf7txM60, Trader Mayne; "20 of 22 SFPs moved 10%+") | weekly bars; swing = 3-bar pivot; when a week trades above the latest unswept swing high but closes below it -> short at the next weekly open, stop above that week's high (mirror at swing lows); exit on the opposite SFP or after 26 weeks. Also the video's own measure on BTC: share of SFPs followed by a 10% move before the stop | BTC weekly (video) + 11 markets weekly (from D1) |
| 2 | 50% retracement of a strong candle (JrdEQwOhCA0, Twisted Trading; 500 trades, 54% win at 1:1) | strong candle = body >= 1.5 x ATR(14); limit order at 50% of its range in the candle's direction, valid 10 bars; stop beyond the candle's far end; target 1R and 1.2R. Variant: stop at the 0.75 level, target 2R (the candle's end) | USDJPY H4 (video) + 11 markets H4 |
| - | o48kLYJqLyA | not testable here: Qullamaggie episodic pivots need the whole US stock market with volume and delisted names; the video's own 45-year test: 2.6%/yr vs 11.6% buy-and-hold, negative in the 2020s | - |
| - | 5KHVU0zOmks | duplicate: discretionary break-and-retest of pre-market / first-5-minute levels (no numbers) | - |
| - | -sOY7gZN1DM | duplicate: crypto dip-buying, 4 rules on 9 coins; the video's own test: all 4 lose | - |
| - | 2ZXq8lPX7ns | duplicate: 1.5-ATR big-candle momentum (failed in an earlier hunt batch) | - |
| - | 2NI44nAh3co | duplicate: MACD + 200 EMA (on BTC) | - |
| - | o5hzNb7TUgY | not testable: Rob Hoffman overlay moving averages not defined; the video's own 100 trades lost 10% | - |
| - | wRGE5V3OB7o | not testable here: small-cap gap-ups with relative volume (no volume in our stock data); the video's own large-cap test ~break-even | - |
| - | Uru3vAxoHUA | not testable: breakout rule not stated; the video's own test lost to random buying | - |
