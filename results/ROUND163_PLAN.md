# Round 163 plan (written 2026-12-31, before any result): scalps found on X, forums and trading sites

User: "find more strategies online, facebook, twitter, reddit, everything ... lets dive first on scalping more".
**What could be read:** web search, X only as search snippets (full posts refused), Facebook only sales pages without rules, Forex Factory and BabyPips refused, Reddit blocks the search tool. Full pages read: milkmantrades.com, fxsnipers.com, curupira.dev, pinescriptforge.com, ripbacktest.com, tradingstats.net, algotr and daytraderreport (Substack), two MQL5 posts, GitHub nyao_scalper, arXiv 2605.04004.
**Already tested here, not repeated:** opening range breakouts, noise area, first 5-minute candle, last half hour, sweeps + FVG, limit fades at VWAP bands, night scalper, gap fills, RSI / EMA scalps, 1-hour panic fades.

## New rules to test (literal first)
- **A. PO10 Extreme** (Milkman Trades, X + site; claims NQ 511 trades, 53% wins, PF 2.55 since 2008): 10m candles from midnight New York, PO = EMA3 of (close - EMA21) / (3 x ATR14 Wilder) x 100. First close beyond +100 buys, beyond -100 sells, candle closing 9:30 to 10:00 (original: 11:00). Next minute's open. Out: 1m PO at 95 against (from the minute after entry), opposite 10m cross, or 15:59. No stop. Extra: stop 1.5 / 3 ATR(10m), without the 1m exit.
- **B. Cascade fade** (curupira, author says dead live; fxsnipers M5 claims 55%, PF 1.82): B1 5-minute move >= 3 / 5 ATR(1m, 60 min) x sqrt 5 with volume >= 3x the last hour, fade, out after 5 / 15 / 30 minutes. B2 5m candle > 3 ATR, volume > 4x SMA20, entry on the first reversal close within 2 candles, stop .2 ATR past the wick, target 2R or half the candle, 24 h at most.
- **C. Morning dip limit** (Milkman): 3m candles, 10:00-12:00 New York, efficiency(15) <= .35, buy limit 1 ATR under the close for 9 minutes, target the candle's middle, stop 1.5 ATR, 15 minutes.
- **D. VWAP 1 sigma scalp** (pinescriptforge, claims 53%, PF 1.43): 1m from 9:30, touch of -1 sigma and a green candle buys, mirror sells, stop 1.5 sigma, target VWAP, 10 minutes.
- **E. Gold straddle** (GitHub nyao, claims PF 2.02): 1-hour ATR14 >= .8% of price (the $34 at $4,200) and 1m ATR7 >= 2x its 288 average: buy stop $1 above, sell stop $1 below, $1 stop, $1 trail. On 1-minute candles with the bad side first, and on our real ticks.
- **F. Monday short** (algojan on X; entry, stop, exit not published, so this is my reading): Monday 9:30 / 10:00 / 10:30, Friday's high not broken yet: sell, stop above today's high or .25 ADR, out 15:55.
- **G. 15-minute range by weekday** (edgeful on X): break of 9:30-9:45, Monday and Wednesday both sides, other days sells only, stop other side, target 1x range or 15:55.
Markets: US100, US500, US30, GER40, gold, BTC, ETH, EURUSD, GBPUSD, USDJPY. 1-minute XM prices 2016/17 to Nov 2026, XM spread at today's level, gold + $0.07.
Size: 1R = the stop; without a stop 1R = 2 ATR(10m) (A) or the usual move (B1).
**Pass:** 100+ trades; money in 2017-22, 2023-24 and 2025-26; t >= 3; still up at 2x spread; then luck over the whole round, neighbours, shifted candles, random entries, and overlap with First push / US100 breakout. A's constants were chosen by its author on 2008-2026, so no period is unseen for it.

## Result (2026-12-31; `results.txt`, `check.txt`, `luck.txt`, `adds.txt`, `straddle.txt`; data to 2026-11-27)
**A. PO10 on US100 PASSES, everything else fails.** 370 versions, 10 markets.
- **PO10, stop 3 x ATR(14) of the 10m chart, signals 9:30-11:00:** 568 trades, 51% wins, 199R (2016-22 134 / 2023-24 24 / 2025-26 41), t 5.6, worst drop 8.6R, 11 of 11 years up. At $33: $56 / $32 / $60 a month, drop $282; 4.7 trades a month. No stop (the posted rule): 319R in units of 2 ATR, worst trade -6R.
- Checks: luck over 339 versions 95% mark t 3.5, max of 2,000 4.9 -> 0.0%; all levels 70-130, candles 5-20m, shifts 1-9 min up in all 3 periods; 10 minutes late 158R; 3x spread 162R; losers 0.15R worse 157R; random side at the same minutes +0.12R against +0.35R (0.00% as good); other days -0.09R; mirrored prices about 0. Second calculation in own code: same 568 trades, 198.9R.
- Afternoon signals (12:00-14:30) fail. US500 without a stop is up too (145R, t 2.9), US30, FX no; Bitcoin 123R, t 2.8.
- **Not a scalp:** held 218 minutes (middle), 10% under 30 minutes. Same family as First push / US100 breakout (daily correlation .46 / .40, same side on 92% of its days).
- Adds: total per $ of drop 23.2 against 15.0 (First push) and 10.3 (US100 breakout). First push trades taken when PO10 had already fired the same way: 178, +0.47R against +0.19R for all; the +1.68R when PO10 comes later cannot be known in advance.
- Against it: its author chose the constants on 2008-2026, so no period is unseen; needs a demo. Stop now about 133 points: the smallest lot (0.1) risks about $13.
- **B-G fail:** cascade fades 0 of 100 make money (its author says it died live too), dip limit 0 of 40, VWAP 1 sigma 0 of 10 (-0.22R at best), Monday short 1 of 60 up in all periods and not significant, 15m range by weekday 2 of 40 (t 1.5 at most). Gold straddle on 99 days of real ticks: 6 of 6 lose (-$0.49 to -$0.65 an ounce a trade, spread $0.55).
- Verdict: PO10 = CANDIDATE for demo. No bot built, nothing started.
