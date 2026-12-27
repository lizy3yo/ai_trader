# Round 148 plan (written 2026-12-25, before any result of this round): the YouTube "First Candle Rule" exactly, on all minute data

User (screenshots of "The First Candle Rule Is The Easiest Way To Become Profitable FAST", Jesse Rogers | Casper Trading, and four shorts): "thats the 1 day candle rule right? everything?"
Round 147 was close but not this: entries on the 5m chart, no fair value gap. The exact rules were tested in November (`tools/first_candle_exact.py`) and failed, but on 440 days (5m) and only 89 days (1m). Now 1-minute data from June 2016 (gold from 2015) to November 2026.
**Rules, taken from the transcripts (range = first candle from 9:30 New York, one trade a day, first valid setup, flat 16:00):**
1. FVG15 = the video in the screenshot: 15m candle; a 5m fair value gap with one of its candles closing beyond the range; limit order at the gap; stop at candle 1's low / high; 2R; setups until 11:00.
2. FVG5M1 = 5m candle, the same gap on the 1m chart, in at the close of its third candle. 3. FVG5M1 limit = the same, limit at the gap (short 3).
4. ENGULF = 5m candle, 1m gap through the level, price comes back into the gap, the first 1m candle that closes beyond the candle before it in the trade's direction; stop at the pullback's low / high.
5. BREAK1M = 5m candle, the first 1m close beyond it; stop at the low / high of the last 3 1m candles (short 4).
6. RETEST5 = 5m candle, 5m close beyond, retest, stop in the middle. 7. ORB30 fixed 2R and 8. ORB30 managed = 30m candle, as in November.
Targets 2R and 3R (ORB30 as described); with and without the user's 4h trend (4h close beyond the 200 and 20 beyond the 50; other trades are dropped).
Markets: US100, US500, US30, gold, Bitcoin, EURUSD. Today's XM spread. $750 a trade. Rules 1, 2, 6, 7, 8 use November's own functions.
**Works on a market if** it makes money in 2015-16, 2017-22, 2023-24 and 2025-26, at least $5 a month per $100 of worst drop, and beats the same trades with a coin-flip direction. About 170 versions: a few good numbers will be luck.
Tool `tools/round148.py`.

## Result (2026-12-25; `results/round148/read.txt`, `check.txt`)
**0 of 168 versions work.** 15 make money (10 on US100, 3 on gold, 2 on US500, 0 on US30, Bitcoin and EURUSD), 1 makes money in every period, none reaches $5 a month per $100 of drop (best 2.5; the 20/50 has 10.1).
- **The video in the screenshot (FVG15, 2R) loses on all six markets:** US100 1,671 trades, 34% wins, -$51,530, drop $69,413; gold 1,916 trades, 34%, -$99,579, drop $116,416. It needs about 33.3% just to break even before costs.
- The 1m version (FVG5M1, 2R) on gold: 2,961 trades, 33%, -$96,935.
- Best: US100, 5m candle + retest + 4h trend + 3R: 686 trades, 31%, $57,124, drop $19,046, but loses $7,883 in 2025-26. The only one positive in all periods: gold, same rule: $39,618, drop $29,877 (0.9 per $100), nearly all from 2025-26.
- Without the spread most versions make a little; the spread eats it. A coin-flip direction with the same stop does about as well.
- Checks: November's US100 trades on the same dates 220 of 220 the same; the two new 1m rules recalculated from raw minutes with separate code: 1,461 of 1,461 the same.
- Assumptions: when a 1m or 5m candle touches the stop and target, the stop counts first; ENGULF is my reading of the shorts, the shorts themselves have no transcript here. Next is round 149.
