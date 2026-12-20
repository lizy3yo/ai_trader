# Hunt batch 10 plan (2026-11-26), written before testing

Rules extracted by two read-only helpers (quotes + timestamps). Costs XM Standard; pass bar unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Larry Williams volatility breakout (0y8yBvqJyXU part B, TestedNQ: PF 1.29 on NQ 2021-26) | regular hours 09:30-16:00 NY: buy stop at today's 09:30 open + 0.5 x yesterday's 09:30-16:00 range, sell stop at open - 0.5 x range; first trigger only (one trade a day); stop = the opposite level; out at the last bar before 16:00. A bar touching both levels counts as stopped (conservative). Checks pre-registered: k 0.4 / 0.6 / 0.7, spread x2, longs / shorts, by year | US100 + US500 M5 (2025-06+) and M15 (2022-08+); 11 markets M15 (same NY hours) |
| 2 | Keltner breakout (TBhv2tofPI8, BacktestedHub, MSFT daily) | EMA20 +- 2 x ATR(10); close above the upper band -> long next open; exit by a 2 x ATR(14) trailing stop from the highest high since entry (checked on closes -> next open). Long only (video) and long + short | 11 markets D1; SPY daily vs buy-and-hold |
| 3 | Inside bar + wick filter (Ug3TYTSqaM4, Profectus AI) | daily: yesterday (C1) inside the day before (C2) and C1 body < 0.5 x C1 range -> today buy stop at C1 high and sell stop at C1 low (one-cancels-other, valid that server day); stop at the other side of C1; target 1R (script) and 5R. Fills and stops replayed on H1 | 11 markets, daily from H1 |
| 4 | Heikin Ashi + MFI (Ga77R3jFL4E, Trader's Landing, "96% win") | close > EMA200, MFI(14) < 20 on the trigger bar, first green Heikin Ashi candle after red -> long next open (mirror: MFI > 80, first red HA); stop 5 ATR(14), target 0.25R | EURUSD H4 (video) + 11 markets H4 |
| 5 | RSI + ADX momentum (uSkGE0ujyn4, TRADING RUSH) | RSI(14) crosses above 70, close > EMA200, ADX(14) > 25 -> long next open; stop at EMA21 (skip if price is not above it); 1.5R. Mirror (below 30) | 11 markets H1 and M15 |
| 6 | Parabolic SAR + Alligator (WxpYH4CmQ1U, TRADING RUSH) | SAR (0.02/0.2) flips below price, Alligator lips > teeth > jaw, close > SMA200, the bar's low above both the jaw and the SMA200 -> long next open; stop at the new SAR; 1.5R. Mirror. (The video's by-eye "good market" split is dropped.) | GOLD M30 (video) + 11 markets M30 |
| 7 | Bullish engulfing next day (CHZjILOv_Mo, TRADING RUSH, "54% up next day") | daily: red candle, then a green candle opening at/below its close and closing above its open, close > SMA200 -> buy next open, sell at that day's close (results in ATR units, coin = random side same day) | 11 markets D1 + SPY/QQQ (ETF) |
| 8 | Stochastic 55 at support (HxlmHHwKB8w, Asia Forex Mentor) | Stoch(55,3,3): %K dipped <= 15 within the last 5 bars and now crosses above %D while below 20; support proxy (the video draws levels by eye): the dip's low within 0.5 ATR of the lowest low of the 50 bars before it. Stop: 10-bar low - 2 ATR; 1.5R. Mirror at resistance. Also without the support proxy | 7 FX majors D1 + H4 (video), 11 markets |
| 9 | Alligator + engulfing scalp (dQh-WXMI0SE, Forex Trading Lions) | M5: the bar's low above all three (displaced) Alligator lines and a bullish engulfing (body engulfs body) -> long next open; stop 0.1 ATR under the lowest line; 1R. Mirror | EURUSD M5 + M1 (video), 11 markets M5 |
| - | 0y8yBvqJyXU part A | duplicate: Donchian band touch + LWTI + volume (the video's own test: PF 1.02) | - |
| - | MaDNoHplj2U | duplicate: slow trend filter + fast oscillator pullback (RSI / Williams %R pullback family), CCI 110 / CCI 5 | - |

## Added check (written after the first run, before running it)
Larry Williams breakout on US100 M15 came close (t 2.7, every year 2022-26 positive) but only 4 years of M15 data exist.
Out-of-sample check on the long hourly history: same rule on US100 / US500 H1 (2011+). On H1 a bar touching both levels
is more common and is still counted as a full loss, so this is a harsher test. Pass needs t >= 3 on US100 H1 over 2011-2022
(the years the M15 test never saw) with both halves positive.

Result of the added check: US100 H1 before 2022-08 (2016-2022): 1166 trades, +0.013R, t 0.7 (2017, 2019, 2020 losing) -> fail; the edge shows up only in 2022-2026.
