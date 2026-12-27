# Round 153: the user's 20/50 entry on every other strategy we tested (written before any result)
User (2026-12-25): "see how we enter in 20/50, can you check all the strategies, maybe we just missed it out".
Source of the list: `results/yt_hunt/TESTED_FAMILIES.md` and rounds 1-152. Left out because there is no candle to enter on or it was done with this exact entry: investing / rotation / options, pairs and spreads, grid, martingale, machine learning, calendar and news (round 150), support / resistance, Fibonacci, supply / demand, FVG, yesterday / week / Asia levels, round numbers (round 151).

## The entry never changes (buy; mirrored for sells)
A whole body beyond the line first; a red candle whose body reaches the line; no body past the "hold" side since then; the very next candle is green and closes past the red candle's wick; stop 1 ATR(14) beyond it; one trade at a time; out after 30 days, with the 4h trend also out on a 4h close beyond the 200.
## A. Lines in place of the 20 and 50
Two lines (first = pullback line, second = hold): 17 EMA pairs, SMA 10/20, 20/50, 50/200, Ichimoku tenkan / kijun, kijun / cloud, cloud top / bottom, Bollinger, Keltner and Donchian middle / outer band.
One line (hold = 0.5 ATR beyond it; SuperTrend and SAR: reach = within 0.5 ATR, hold = the line itself, changed before any result because a body at the line flips them): SMA, WMA, Hull, DEMA, KAMA, VWMA and regression line, SuperTrend, Parabolic SAR, VWAP (day, week), yesterday's POC / value area, pivots P and R1/S1, day / week / month open, yesterday's close, 1h / 4h / daily 20 and 50 EMA, retest of a 20 / 55 / 100-candle breakout, London and New York opening range, trendline through two swings, NONE (only the candles).
## B. Their signals as one extra condition at the entry
RSI, RSI(2), Stochastic, CCI, MACD, ADX / DMI, SuperTrend, SAR, Heikin Ashi, Ichimoku cloud, Bollinger touch / breakout / squeeze, breakouts, sweeps, structure (15m, 1h, 4h), divergence, big candle, volume, outside bar, hammer, inside bar, three candles, day / week open, daily trend and momentum, yesterday quiet / inside / NR7, VWAP, POC, opening ranges, first 4h candle.
## Settings
Every line x (no condition or one condition) x 15m / 30m / 1h x hours 3-10 New York / all x 4h trend / any x 2R / 3R / 5R. Gold first, then the standard markets + US100, US500.
## How it is judged ($750 a trade)
- Control: EMA 20/50 must give 182 trades, $103,537 back.
- Pass = 100+ trades, up in 2015-22, 2023-24 and 2025-26, 5+ a month per $100 of drop, AND it does so more often than luck: edge set to zero, whole weeks given random signs, same count over all versions.
- Then on the survivors: neighbours, random entries of the same candle pool, other markets, second calculation. Honest choice: best of 2015-22, then 2023-26. Versions that are mostly 20/50 trades are marked as such.

## Result (2026-12-25; `results/round153/read_*.txt`, `chance.txt`, `small.txt`, `btc.txt`, `final.txt`, `cap.txt`, `check.txt`)
About 895,000 versions on 12 markets (64 lines x 49 conditions x settings). Control: the 20/50 comes back exactly (182, $103,537).
- **Gold: we did not miss one.** At the 20/50 settings no other line comes near: next best per $100 of drop 21/55 (6.6, 86% the same trades), then 20/100, 10/50, SMA 20/50 (about 3); VWAP $39,817 (drop $24,906), breakout retest $51,282 ($24,726), SuperTrend $20,432 ($21,205), Ichimoku $36,081 ($26,261), Bollinger middle $29,230 ($62,810). 93 versions pass the money limits, luck gives 84 on average (as many in 31% of worlds); 59 of them are mostly 20/50 trades with a filter, the other 34 are fewer than luck gives (81).
- Adding a condition to the 20/50 does not clearly help: above the day's VWAP is best (177 trades, $102,933, drop $5,776, against $103,537, $7,241).
- Lead, not taken: gold 30m EMA 12/26 with 12-month momentum (141 trades, 33%, $94,279, drop $6,419); the pairs next to it (10/20, 13/21, 9/21) lose $9,000 to $17,000 in 2023-24.
- FX: 5-23% of versions make money, average -$71 to -$186 a trade. ETH average -$105, US100 -$5 (83 pass, luck 181), US500 -$44.
- **LEAD: Bitcoin 1h, the same entry on the 50 simple moving average** (hold 0.5 ATR, with the 4h trend, all day, 5R): 151 trades, 30%, $96,717; a 2018 price gap paid $15,862 on one trade, so with wins capped at 5R: **$82,546, about $737 a month, drop $6,305, 10 of 10 years up**, periods $47,500 / $13,409 / $21,636. Double spread $75,432. Beats 2,000 random picks of the same candles 100% ($23,853). Neighbours 45, 55 and EMA 50 up in all periods ($50,410 to $57,384); 40 and 60 weak, hold 0.25 loses $2,073 in 2023-24.
- Against it: only on 1h (15m $58,670 with drop $53,697, 30m loses), only 5R is strong, ETH the same rule $14,987 with drop $17,625, 2R loses in 2023-24, and it was picked from very many versions. Among the 1,708 Bitcoin versions without an extra condition luck gives one this good per $ of drop in a few % of worlds (see `small.txt`), this strong a t in about a third.
- Together with the gold 20/50: monthly correlation about 0. Overlap with the breakout team's Bitcoin bot NOT measured.
- Checks: second calculation 184 of 186 entries the same (2 differ only in the clock time of a candle at a data gap), 184 of 184 the same winner or loser. A first neighbour run ignored its switch (sys.argv replaced by an import) and was redone.
- Decision: 20/50 unchanged. Bitcoin 1h 50 average = WATCH, demo candidate if the user wants it. Next is round 154.

## Demo bot (2026-12-25, user: "built it and also put it in Trade by hand")
`config_zone_btc.yaml` (magic 620168, 2%, demo only, `line_sma: 50` in `bot/strategies/ema_zone.py`), dashboard set "50 Line Bitcoin" (may run beside the others), tab "50 line, Bitcoin 1h" on Trade by hand (`results/round153/page.py`, `tools/dashboard_byhand.py`). Not started; the user starts it.
- `tools/line_check.py`: 142 of 142 research trades on the same candle and side, 1 extra; 1 result differs (2023-11-30: target missed by the bot, +4.8R in the research). Bot $67,736 against $72,952 over the same time, drop $6,220. `tools/line_live_check.py`: same signals with only the live history.
- Overlap with Breakout Bitcoin (`overlap.txt`, June 2018 on, $33 a trade): 48 of 143 trades open at the same time, all buys, never opposite. New $29 a month (drop $274), breakout $49 ($337), both $78 ($424); monthly correlation 0.21.
- Skipped signals: 4h against -$67 a trade, only the wick -$264, closed inside the wick +$116, body past the limit +$282, every rule fine +$515.
