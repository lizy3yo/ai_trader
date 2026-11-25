# Round 25 test plan (2026-11-23), written BEFORE any backtest

7 Trading Lab videos (transcribed to `videos/*.txt`). Code: `tools/video_r25_test.py` (engine of rounds 21-24:
real XM Standard spread + swap, signal on the close -> fill next open, stop first, no target on the fill bar).
Markets: 7 FX majors, GOLD, BTCUSD, US500Cash, US100Cash. **A** = the video's exits (our choice where the video
gives none, marked *), **B** = usual exits (1.5 ATR stop, 2R, EMA200 side), coin = random side, same entry/stop/exit bar.
New this round: every intraday result is also **split by session** (NY time: Asia 19-03, London 03-08,
Overlap 08-12, NY pm 12-17; 2016+ only) and has a **2025-26 column** (held-back years).

| # | Video | Rule as coded | Charts |
|---|---|---|---|
| 1a | BEST MACD 86% | MACD(12,26,9) crosses up BELOW zero, price above EMA200 -> long (mirror short); stop just below EMA200 (-0.1 ATR), target 1.5R | M5-D1 |
| 1b | same | + price touched a 2-touch support in the last 5 bars | M5-D1 |
| 2a | Bollinger + RSI | BB(30,2): price below the lower band AND RSI(13) < 25 -> long (above upper + RSI > 75 -> short); target the middle band; stop* 2 ATR | M15-D1 |
| 2b | same | + skip when the bands are narrow (bandwidth in its lowest 20% of the last 100 bars) | M15-D1 |
| 2c | same | divergence: a lower low below the band with a higher RSI low, after RSI < 25 -> long; stop* low - 1 ATR; target the middle band | M15-D1 |
| 3 | EASY Scalping | SMA 20 > 50 > 100; price closes under the 20; Williams fractal (2) arrow (known 2 bars later); stop below the 50 (below the 100 if price went under the 50); skip if a close under the 100; target 1.5R. Also EMA version | M1, M5, M15, H1 |
| 4a | Heikin Ashi | HA doji (small body, both wicks) in the new colour after 3+ opposite candles, then 2 big HA candles with no wick on the far side -> enter; stop* pattern low; target* 1.5R | M5-D1 |
| 4b | same | + Stochastic(14,3,3) %K under 20 (over 80) within 10 bars before the doji | M5-D1 |
| 5a | Price Action Secrets | big candle with no wicks (marubozu) -> its open is a level; first return to it that closes back -> enter; stop* level - 1 ATR; target* 1.5R | M15-D1 |
| 5b | same | mean reversion: close 3 ATR beyond SMA50 -> trade back; target SMA50; stop* 2 ATR | M15-D1 |
| 5c | same | weak pullback (< 38.2% of a 3-ATR leg) confirmed -> continuation; stop* below the pullback; target* 1.5R. 5d = strong pullback (> 38.2%) for comparison | M15-D1 |
| 6a | Identify Trends | SuperTrend (12,3)+(10,1)+(11,2) all one colour -> enter; exit when any flips; stop the (12,3) line. 6b = same with 1.5R target | M15-D1 |
| 6c | same | SuperTrend(10,3) + EMA200 agree -> enter; exit on the SuperTrend flip. 6d = 1.5R | M15-D1 |
| 6e | same | SuperTrend(10,3) + price outside the Ichimoku cloud -> enter; exit when price closes back in the cloud | M15-D1 |
| 7 | Avoid False Breakouts | 2-touch support AND resistance; break by a momentum candle (body >= 1 ATR, most of it beyond) or 3 same-colour candles with the 3rd closing beyond; stop just inside the level; half at 1.5R, stop to that price, rest out on the Chandelier(22, 2) flip | M15-D1 |

Pass (unchanged): t >= 3 pooled, beats the coin, most markets positive, both halves positive -> then the one-try
final exam, lot-size check and the report card.
