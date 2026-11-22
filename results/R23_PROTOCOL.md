# Round 23 test plan (2026-11-21), written BEFORE any backtest. Waiting for the user's OK.

Videos (Trading Lab, transcribed to videos/*.txt): "How She Made MILLIONS Using The MACD",
"You're Using The RSI WRONG...", "How I Avoid False Breakouts New Technique",
"I Found A Secret To Fair Value Gaps".

## Markets (standing universe)
EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, US500Cash,
+ US100Cash (the videos trade US stocks such as AMD and Microsoft; the Nasdaq is the closest market we have).

## Data (XM MT5, real recorded spreads)
| Chart | History |
|---|---|
| 5-minute | ~16 months (2025 → Nov 2026) |
| 15-minute | ~4 years (2022 → Nov 2026) |
| 1-hour | 2001–2013 → Nov 2026 (by market) |
| 4-hour / daily | 2000s → Nov 2026 (forex before 1999 excluded) |

## Rules, exactly as taught (A = the video's own stop/target)
1. **MACD "Anti" (Linda Raschke)**: MACD 3/10/16, simple averages, no histogram. Long: the MACD line makes
   a new high above its previous swing high; the signal line slopes up; the MACD line pulls back to or
   through the signal line; enter when the MACD line turns back up while the signal line still rises.
   Stop just below the low of the pullback, target = the recent high. Mirror for shorts.
   Charts: 5-min, 15-min, 1-hour (the video's example), 4-hour, daily.
2. **RSI reversal, multi-timeframe**: RSI(14) above 80 (below 20) on the entry chart AND on the next two
   higher charts; then two hesitation candles; enter the moment price breaks the low (high) of those two
   candles. Stop beyond the two candles. Exit half when RSI returns to 50, the rest at the daily VWAP
   (built from tick volume). Charts: 5-min (confirm 15-min + 1-hour), 15-min (1-hour + 4-hour),
   1-hour (4-hour + daily).
3. **RSI pullback ("the right way")**: strong trend = RSI stayed in the 50–80 zone (the last 20 bars never
   below 45) while price trends up; when RSI dips back to 50, buy the pullback. Mirror for downtrends.
   The video gives no stop/target, so: stop 1.5 × ATR, target 2 × stop. Charts: 15-min, 1-hour, 4-hour, daily.
4. **False breakouts (liquidity + FVG)**: equal lows (two swing lows within 0.15 ATR) with an unfilled
   higher-timeframe bullish fair value gap below them. Price sweeps the equal lows into that gap: buy at
   the gap, stop below the gap, target = the equal highs (the liquidity on the other side). Mirror for
   shorts. Charts: 15-min with 1-hour gaps, 1-hour with 4-hour gaps.
5. **Valid FVG, 6 factors**: bullish gap that (1) is untouched, (2) the touching candle closes inside or
   above it, (3) a prior support level sits inside it, (4) is the lowest untouched gap of the move,
   (5) sits in the lower (discount) half of the move, (6) formed while breaking the previous high.
   Enter at that candle's close, stop at the low of the gap's big candle, target = the high of the move.
   Mirror for shorts. Also run with plain gaps (no factors) to see whether the 6 factors help.
   Charts: 15-min, 1-hour, 4-hour.

## Second version of every rule (B = the user's usual exits)
Same entries, but stop = 1.5 × ATR, target = 2 × stop, only in the direction of the 200 EMA.

## Costs and fills
Real spread (the recorded bar spread or today's XM spread, whichever is wider, scaled to price), real
overnight swaps, longs buy at the ask, shorts at the bid. Limit orders fill only when price reaches them.
If stop and target fall in the same candle, the stop counts first. No target on the entry candle.

## Pass rules (unchanged)
Luck score (t) ≥ 3 over all markets together, clearly better than a coin flip on the same entries,
profitable in most markets and in both halves of the data. A rule that passes gets: the one-try final
exam on hidden recent data, then the lot-size check (`tools/lot_check.py`) and a place on the report card.
