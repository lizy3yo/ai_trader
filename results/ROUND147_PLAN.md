# Round 147 plan (written 2026-12-25, before any result of this round): one candle a day on gold

User: "what about a 1 candle per day get what i mean ... the 1 candle trade per day". Read as: mark ONE candle a day, trade its high or low, at most ONE trade that day.
Done before: "First Candle Rule" (YouTube, failed), gold opening range all day 15 / 30 / 60 minutes (-0.03 to 0.00R, failed), pooled opening ranges and yesterday's high / low sweeps (failed). New: the user's 4h trend on top, the retest, more openings, and the stop in the middle.
**The one candle (18):** the first 5, 15, 30 or 60 minutes after 18:00 (gold opens), 3:00 (London), 8:00 (New York) and 9:30 (US stocks), New York clock = 16; the 4-hour candle midnight-4:00; yesterday's whole day.
**Entry on the 5m chart after that candle has closed, first signal of the day only, until 15:55 New York:** BREAK = a 5m candle closes beyond the high (buy) or low (sell); RETEST = after such a close price touches the level again and a 5m candle closes back beyond it in the trade's colour (cancelled by a close past the middle); FADE = after such a close a 5m candle closes back inside, trade the other way.
**Stop:** BREAK and RETEST: the other side of the candle, or its middle. FADE: the furthest price since the break. No trade if the stop is closer than 5 spreads. **Target:** 1, 2, 3 or 5R; always out at 16:55 New York the same day.
**Trend:** none, or the user's 4h trend (4h close beyond the 200 and 4h 20 beyond the 50; only trades in its direction).
18 x 5 x 4 x 2 = 720 versions. Gold March 2015 to November 2026, minute data, today's XM costs, $750 a trade, periods 2015-16 / 2017-22 / 2023-24 / 2025-26.
**A version works if** it has 100 trades or more, makes money in all four periods, at least half the 20/50's profit per $ of worst drop (5 per $100), at least 3 in 4 of its neighbours (one step in candle size, target, or stop) make money, and its t-value is reached by the best of 720 no-edge versions less than 5% of the time (days resampled together, 1,000 times, each version's average set to zero).
Tool `tools/round147.py`.

## Result (2026-12-25; `results/round147/read.txt`, `check.txt`, `months.py`)
**0 of 720 pass. One candle a day does not work on gold.** 59 of 720 versions make money, 2 in all four periods, the average version loses $54 a trade at $750. 504 day and version pairs calculated again minute by minute: identical.
- The highest t-value is 1.97; the best of 720 no-edge versions reaches that 98% of the time (middle best 2.76, 95% limit 3.60). So even the best one looks like luck.
- **Best: 4h candle midnight-4:00 New York, break, other side, 4h trend, 5R:** 1,641 trades, 44% wins, $76,193 ($540 a month: 1,377 / 377 / -48 / 864), drop $19,288 (2.8 per $100; the 20/50 has 10.1), 3 losing years.
- Yesterday's candle, break, 4h trend, 2R: 1,221 trades, 50% wins, $26,662, drop $13,491, 5 losing years; loses in 2017-22.
- First 15m candle at 9:30, break, 4h trend, 2R: 1,740 trades, 41%, -$25,126, drop $69,468. Every 18:00 version loses.
- The user's 4h trend helps (average -$44 instead of -$63 a trade) but not enough. Bigger candles are better: yesterday 27 of 40 make money, 4h 12 of 40, the first 5-60 minutes 20 of 640. Next is round 148.
