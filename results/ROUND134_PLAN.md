# Round 134 plan (written 2026-12-24, before any result of this round): which confluence helps the pullback on gold 5m and 15m, and the 8/13/21

User: "in the 5m and 15m this is where we can look at, can you check in here, what confluence we can add that i can do tho"; "what about the 8 13 21 also".
Gold, entry on 5m and 15m, 4h 200 EMA trend, buys and sells, stop 1 ATR beyond the entry candle. Two setups: **A** = the 20/50 pullback (round 130 rule); **C** = the same with the 8 and 21 EMA as the zone and 8 / 13 / 21 stacked in order at the signal.
Ways out: target 5R, 3R, 2R, or half at 1R and the rest at 5R with the stop at the entry.
**Confluences, all readable on a chart (mirrored for sells):** HELD (at most one close past the line: the 20 in A, the 13 in C; signal closes back beyond the first line) | 1h 20 over 50 | price over the 1h 200 | 4h 20 over 50 | price over the chart's own 200 | 8/13/21 stacked on the chart | stacked on 1h | London (3-8 am New York) |
New York (8 am-noon) | London or New York | RSI 14 over 50 | ADX 14 over 25 | MACD over its signal line | first pullback after the crossover | strong signal candle (body 60% of its range) | big signal candle (1 ATR or more) | room of 2R to yesterday's high | already above yesterday's high | above today's open |
yesterday's candle green | $50 round number within 1 ATR of the pullback low | higher highs and lows on the chart | the same on 1h | the same on 4h | ATR above its 100-candle average | lines at least 1 ATR apart | slow line rising over 10 candles | pullback into the 38-62% Fibonacci of the leg | old swing high as support |
no NFP / CPI / FOMC within 2 hours | spread at most 5% of the risk.
All singles and all pairs. $33 a trade, 2017-22 / 2023-24 / 2025-26.
**Honest pick:** best single and best pair by t-value on 2017-22 only (40 trades or more), then read on 2023-24 and 2025-26. **Passes** if the pick makes money in both later periods and a shuffled search (same trades, results shuffled within each period, 300 times) finds an equally good best one less than 5% of the time.
Also shown: how many are positive in every period against the number luck gives. Finalists are also run on BTC and ETH and with 1.5x spread. Tool `tools/round134.py`.

Added while the search ran, before any result was read (user: "it can be in 8 13 and 21 tho the support with 4h 200 ema trend also"): setup C split by the deepest line the pullback reached: held at the 8 (bodies closed past the 8 only), at the 13 (closed past the 13, wicks never touched the 21), at the 21 (a wick touched the 21, no body beyond it). `results/round134/lines.py`

**Harder check, written after reading the search, before its own result** (`results/round134/hard.py`). Three finalists on gold 15m: F1 = 20/50, 5R, 4h 20 over 50 + London or New York; F2 = 8/13/21, 5R, first pullback + strong candle (also the honest 2017-22 pick); F3 = 20/50, 3R, Fibonacci 38-62% + London or New York.
(a) luck over the whole family (all 4 ways out x all singles and pairs of that setup, 1,000 shuffles); (b) neighbours: targets 3 to 8R, hours moved by an hour, candle body 50-70%; (c) every year; (d) against random entries with the same confluences, side, stop size and way out; (e) without the best 5 trades. Holds if (a) < 5%, neighbours positive in most, and (d) < 5%.

## Result (2026-12-24, `results/round134/results.txt`, `hard.txt`, `lines.txt`, `held.txt`)
- **5m: nothing.** 20/50 loses with every way out (-$45 to -$56 a month); 0-2 of 445 sets positive in every period, fewer than luck. 8/13/21 $4 a month at 5R, negative otherwise; no pick passes.
- **8/13/21 as support** (4h 200 trend): 5m $4, 15m $2, 1h $5 a month at 5R, no line (8, 13 or 21) holds clearly better; BTC / ETH 15m $11 / -$3.
- The strict honest picks: 20/50 15m 5R, London alone: $20 / 6 / 7 a trade, positive later, shuffle 8% (just misses). Pair line held + London or New York fails 2025-26. 8/13/21 15m first pullback + strong candle: $15 / 23 / 5, positive later, but family luck 22.9% -> no.
- **CANDIDATE F1: gold 15m, 20/50 pullback, 4h 200 trend, 4h 20 over 50, signal candle closing 3 am-noon New York, stop 1 ATR beyond the entry candle, target 5R:** 165 trades, 28% wins, $22 / 20 / 19 a trade, $30 / 28 / 27 a month (average $29), 9 losses in a row, worst drop $344, 10 of 10 years up, 1.5x spread $26.
  Family luck 4.7%, random entries with the same confluences as good 0.2%, targets 2-8R and every shifted window positive in all periods. The rest of the day loses (noon-midnight New York -$4 a month).
  Against it: picked after seeing all years, one of four families searched, and it does not work on BTC (-$5 a month) and is weak on ETH ($5). F3 (Fibonacci 38-62% + the same hours, 3R): 39% wins, $12 a month, 82 trades, family luck 6.1%.
- Not on the dashboard, no bot. Next is round 135.
**F1 by month and on a GFT $100K 2 Step (user's question, `months.txt`, `prop.txt`):** at $33: best January 2020 +$367, worst January 2019 -$132; 39 months up, 54 down, 26 without a trade. At $750: best +$8,229, worst -$3,100, average $644, worst drop $8,132, best year 2020 $14,952, worst 2023 $97.
Exam within 24 months (starts 2017-22 / 2023-24): $500 passed 11 / 17%, $750 53 / 67% in 16 / 15 months, $900 60 / 67% in 13 months; none failed. Funded $750: $262 / 299 a month to the trader, none lost ($900: 1 / 8% lost). Far behind the breakout team (100 / 100%, $1,296 / 1,550). GFT rules as in round 127.
