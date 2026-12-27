# Round 140 plan (written 2026-12-25, before any result of this round): more and better trades from the user's 20/50

User: "you see how easy my start in 20/50 right, can you explore more, to have a better quality and quantity".
**Base (what the demo bot trades):** 4h close beyond the 4h 200 EMA, 4h 20 on the trend side of the 50, 20/50 cross on the chart, price moves away, a body comes back to the 20 and none goes past the 50, the next candle closes beyond that candle, stop 1 ATR past the entry candle, 5R, out when the 4h trend breaks or after 30 days, one trade at a time, $33.
The rule stays easy to see on a chart: every change below is one simple sentence.

**A. More markets** (base rule, nothing tuned): 7 FX majors, BTC, ETH, US100, US500, US30, US2000, GER40, UK100, JP225, on 10m, 15m, 20m, 30m, 1h; closes 3 am-noon New York (the 15m gold window of round 136), also 3-10 am.
  A market passes if on 15m it has 40 trades or more and makes money in 2017-22, 2023-24 and 2025-26, the 10 + 15 + 20 + 30m charts added up do so too, and that family beats 95% of random entries (same market, hours, 4h side, stop rule, target).
**B. More entries** (8 versions): start FRESH (a body past the 50 ends the setup until a new cross) or AGAIN (it lives again once a whole body is back above the 20 while the 20 is over the 50); touch by BODY or WICK; WAIT 1 (the very next candle) or up to 3 candles for the close beyond the pullback candle.
**C. Ways out** (4): 5R, 3R, half at 2R and the rest at 5R with the stop at the entry, RIDE50 (no target, out when a candle closes past the 50 on the chart).
**D. Hours** (3): 3-10 am, 3 am-noon, all day.
  B x C x D = 96 versions on gold 15m. A version replaces the base if it makes more a month, makes money in all three periods, has at least as much money per $ of worst drop, and does the same (money in all three periods) on the 10 + 20 + 30m charts added up. Honest check: the best on 2017-22 alone, read on the later years. Luck: results shuffled inside each period, how often the best of the 96 is as good.
**E. Better quality:** 10 filters not tested in round 134, judged on gold 15m and then on the 10 / 20 / 30m trades that 15m did not choose: daily close beyond the daily 50 EMA; EURUSD 4h on the same side (weak dollar for a buy); cross at most 50 candles old; stop at most 2.5 ATR; pullback of 1 candle; 200 EMA of the chart beyond; not Friday; not Monday; 4h close at least 1 ATR from the 200; the 4h 20 rising. A filter stays if $ a trade rises by 20% or more on 15m and on the other charts together, in total and in at least 2 of 3 periods, and keeps half of the trades.
**F. Together:** gold on several charts with the risk split, plus every market and version that passed, next to the Breakout team: money a month, months up, worst drop, at the same worst drop.
Costs: today's XM spread and swaps; everything kept is also run with 1.5x spread. Tool `tools/round140.py`. Base on gold 15m must give 152 trades (3-10 am) and 169 (3 am-noon).

**Added after reading A to D, before its own result.** No version meets the replace rule (the base has the most money per $ of drop). The loosest version, LOOSE = AGAIN + WICK + up to 3 candles, 5R, 3-10 am, makes the most money ($44 a month, 6 trades a month) and is one of 8 that make money in every period on the other charts too. So: LOOSE unchanged on the 16 other markets (picked on gold, so those markets are a fresh look), against random entries; and the filters of E on both the base and LOOSE.

**Added after reading LOOSE on the other markets and the filters, before its own result.** One filter stays for both versions: the chart's 50 EMA beyond its 200 EMA (F200). Next (`team.py`): F200 on BTC and GER40 (not used to choose it), 1.5x spread, luck of the 96-version search (results shuffled inside each period, 500 times), LOOSE by year, and everything next to the Breakout team. LOOSE + F200 on BTC and GER40 count only as leads: both missed the strict pass of A by one number (BTC 2023-24 on the other charts, GER40 2017-22 on 15m).

## Result (2026-12-25; `markets.txt`, `versions.txt`, `versions GER40Cash.txt`, `loose.txt`, `filters.txt`, `team.txt`)
**No free lunch: the user's own rule stays the best quality. One filter improves it a little; more trades are possible but each dollar of drop earns less.** $33 a trade, closes 3-10 am New York, 5R.
| | Trades a month | Wins | $ a month (2017-22 / 2023-24 / 2025-26) | Worst drop | Years up |
|---|---|---|---|---|---|
| Base, gold 15m | 1.3 | 29% | 31 / 23 / 31, avg 29.6 | $304 | 9 |
| **Base + F200** (15m 50 EMA beyond the 15m 200) | 1.1 | 31% | 27 / 30 / 39, avg 30.0 | $304 | 10 (2023 $0) |
| LOOSE + F200, gold 15m | 5.5 | 22% | 38 / 62 / 75, avg 50.1 | $1,402 | 9 |
| LOOSE + F200, gold + BTC + GER40, half risk each | 17.2 | 21% | 57 / 71 / 106, avg 69.3 | $1,427 | 9 |
- **A, markets:** the base rule passes on gold only. FX loses. GER40 is the nearest (25% wins, $17 a month, 2017-22 -$2).
- **B to D, 96 versions:** 58 make money in every period, 8 on the other charts too, none meets the replace rule. 5R beats 3R, half at 2R and RIDE50. The best on 2017-22 alone is the base itself. Luck: a shuffled search reaches its t in 6.8% (just misses 5%).
- **LOOSE** beats random entries on gold, BTC and GER40 (0.0% each, the last two not used to choose it), but misses the strict pass on BTC (other charts lose in 2023-24) and GER40 (-$0.4 in 2017-22 on 15m). BTC falls from $61 to $36 at 1.5x spread. FX and the other indices lose. LEADS, not passes.
- **E, filters:** only F200 stays, on both the base and LOOSE. Weak dollar, daily trend, day of the week, stop size, young cross: no.
- **F, next to the Breakout team** ($239 a month, drop $815 at $33): + base + F200 = $269, drop $874, months up 73 -> 76%, correlation +0.02; + the three LOOSE at half risk = $309, drop $953, wins 46 -> 39%, 19 losses in a row; at the team's own drop $251 and $264.
- F200 is not in the demo bot yet (asked the user). Next is round 141.
