# Round 141 plan (written 2026-12-25, before any result of this round): every EMA crossover from 1 to 50 on the 1m to 5m charts

User: "so not a single ema works for 1m and 5m? 1m - 5m? or crossover based on it from 1-50". Before: 5m with 78 pairs of 13 EMAs (round 135), 1m only the 20/50 (round 136), 2m to 4m never.
Gold, 1m, 2m, 3m, 4m, 5m, buys and sells, all 1,225 pairs of EMA 1 to 50 (EMA 1 = the closing price, so 1/N is price crossing one EMA).
- **CROSS**: enter when the candle of the cross has closed. **PULL**: the user's pullback (body back to the fast line, none past the slow line, next candle closes beyond it), 78 pairs of 3, 5, 8, 10, 13, 15, 20, 21, 25, 30, 34, 40, 50.
- Stop 1 ATR past the entry candle; targets 1R, 2R, 3R, 5R (at most 5 days). CROSS also FLIP: no stop or target, out when the lines cross back.
- Sides: ALL, TREND (4h close beyond the 4h 200 EMA), CHECKS (TREND + 4h 20 on that side of the 50 + closes 3 am-noon New York).
(1,225 x 5 + 78 x 4) x 3 x 5 charts = 96,555 versions. $33 a trade, today's XM spread. Also shown before the spread.
**A version works if** it has 100 trades or more (15 in each period), makes money in 2017-22, 2023-24 and 2025-26 with one trade at a time, at least 3 in 4 of its neighbours (each EMA one step up or down) make money in total, and the same version makes money on at least one more market (BTC, EURUSD, US100). Luck: with so many versions some look good by chance; the best is compared with the same search on results moved to random other days.
Tool `tools/round141.py`; the trade engine is checked against round 133's on 300 trades.

## Result (2026-12-25; `GOLD.txt`, `cluster *.txt`, `others.txt`, `rule.txt`, `luck.txt`)
**1m and 2m: nothing. 3m to 5m: some versions pass the plan's rule on paper, but gold is not better than luck and the drop is about $4,000 at $33 a trade. Nothing here replaces the 15m 20/50.**
| Gold | Versions with enough trades | Up after the spread | Up before the spread | Up in every period |
|---|---|---|---|---|
| 1m | 19,299 | 0.0% | 71.3% | 0 |
| 2m | 19,279 | 0.0% | 48.5% | 0 |
| 3m | 19,263 | 1.4% | 59.4% | 123 |
| 4m | 19,243 | 3.4% | 65.4% | 124 |
| 5m | 19,239 | 5.9% | 72.9% | 220 |
- **The spread is the reason:** average version on 1m +$0.05 a trade before it, -$8.71 after; on 5m +$0.80 and -$2.89.
- **No filter (ALL): 0 versions in every period on any chart.** Nearly all that survive are CHECKS + FLIP (in on the cross, out when the lines cross back).
- **Plan's rule on 5m:** 220 up in every period, 208 with good neighbours, 183 also up on another market (US100 175, BTC 16, EURUSD 0). 3m and 4m were not run on other markets.
- **Luck, FLIP + CHECKS, 40 shuffles:** gold 202 of 1,225 up in every period, shuffles reach that 18% of the time and the best t 28% -> not better than luck. US100 327 of 1,225: 5% and 8% -> LEAD, borderline.
- **18/33 and 19/31 FLIP** (with swaps): gold about $55 a month, 26 trades, 28% wins, drop about $4,000, 1.5x spread $14 to 16. US100 about $85 a month, 29 trades, 27% wins, drop about $4,200. BTC and EURUSD lose. A trade can lose far more than $33 (no stop).
- **8/13 pullback gold 5m, 5R:** $20 a month, 199 trades, 23% wins, drop $666, 6 of 10 years up; neighbours 8/10 and 10/15 lose -> not trusted.
- Next is round 142.
