# Hunt batch 19 plan (2026-11-26), written before testing - new rules from screen files s010-s016

Costs XM Standard; pass bar unchanged (t >= 3, beats coin by 0.02R, > half of markets, both halves).

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Gold 5-min NY-open fade (PSbjFBGT42U, Transparent Fx Academy; "profitable every year 2021-26, 3.7% drop at 1% risk", no costs stated) | short only. At 09:30 NY: the last close is above the close 3 hours earlier AND below EMA150. Within the first three 5-min bars after 09:30, the first red bar closing below the EMA -> short at the next open; stop and target both 3 x ATR(14); out by 16:00 NY | GOLD M5 (2025-06+). Longer proxy: GOLD M15 2022-26 with EMA50 (same 12.5-hour span) and the first M15 bar |
| 2 | Yen trend turn (laNeMMUs5Uo, SoloQuantTrader; 56 trades 2008-26, 70% win, yen futures) | yen price = 1 / USDJPY. SMA60 slope (SMA60 minus SMA60 two days ago) turns from <= 0 to > 0 and the close is above SMA60 -> buy yen (= sell USDJPY) next open; stop 2.3% away, target 1.15% (the video's 320 / 160 ticks at a typical yen price); also exit at the next open after a close above the prior day's high (yen terms). Same rule long-only on the 11 markets' own prices | USDJPY D1 2008-26; 11 markets D1 |
| 3 | Trendline break (i_mNexA_9TU, Algovibes testing Tori Trades; 4h +$348k but $224k from the Nasdaq; 1h = random) | swings = 3-bar pivots (1 bar each side; variant 5-bar). Upper line through the last two confirmed swing highs, lower line through the last two swing lows, both extended. Close crossing above the upper line -> long next open, stop on the lower line, trailed bar by bar (only in the trade's favour); mirror for shorts; no target | 11 markets H4 and H1 |
