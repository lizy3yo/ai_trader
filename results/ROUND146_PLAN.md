# Round 146 plan (written 2026-12-25, before any result of this round): the 8/13/21 with exactly the 20/50 rule

User: "did we try that in 8 13 21 tho? when we can trade the 13 and 21 with the same principle as that 20 50". Rounds 121, 134 and 135 tested the 8/13/21 with older rules (engulfing candle or candle colour, 4h structure, hours until noon); never with the final rule.
**Same rule, other lines.** "Door" = the line the pullback body must reach, "wall" = the line no body may pass, even partly, since the crossover. Everything else as the final 20/50 rule: last 4h close beyond the 4h 200, crossover on the chart, one whole body beyond the door first, red pullback (green for sells), next candle closes past its wick, entry candle closes 3 to before 10 am New York, stop 1 ATR beyond the entry candle, out on a 4h close beyond the 200 or after 30 days, one trade at a time.
**Lines (5):** 13/21; 8/13; 8/21; 8/13/21 in order with door 8 and wall 21; 8/13/21 in order with door 13 and wall 21. **BASE** = 20/50.
**4h check (2):** 4h 20/50 on the trend side as now; or the same lines on the 4h (13/21, 8/13, 8/21, 8/13/21 in order).
**Charts (6):** 5m, 10m, 15m, 20m, 30m, 1h. **Targets (3):** 5R (main), 3R, 2R. 5 x 2 x 6 x 3 = 180 versions. Gold, March 2015 to November 2026, minute data, today's XM costs, $750 a trade, periods 2015-16 / 2017-22 / 2023-24 / 2025-26.
**A version works if** it has 60 trades or more, makes money in all four periods, makes at least half as much per $ of worst drop as BASE on 15m, most of the other line sets on the same chart and the two next charts also make money, and its average signal beats 95% of random entries (same day side, hours, stop sizes and target). With 180 versions about a handful will look good by luck.
**Worth adding** if, traded next to BASE (both may be open), profit per $ of drop does not fall.
Tool `tools/round146.py`.

## Result (2026-12-25; `results/round146/<tf>.txt`, `read.txt`)
**0 of 180 pass. The 8/13/21 does not work with the 20/50 rule.** Second, candle-by-candle calculation of the signals (15m 20/50, 13/21, 8/13/21 door 13; 1h 8/13): identical. 100 versions lose, 80 make money; the most profit per $100 of drop with 60 trades or more in all four periods is 1.3 (20/50 on 15m: 10.1).
| 15m, 5R, $750 | Trades | Wins | Total | Drop |
|---|---|---|---|---|
| **20/50** | 182 | 30% | $103,537 | $7,241 |
| 13/21, 4h 20/50 / 4h 13/21 | 80 / 73 | 14% | -$13,691 / -$12,876 | $18,944 / 15,915 |
| 8/13 | 65 / 56 | 14 / 18% | -$10,466 / $745 | $14,859 / 13,975 |
| 8/21 | 226 / 210 | 15% | -$24,144 / -$20,755 | $24,427 / 28,353 |
| 8/13/21 door 8 | 270 / 232 | 17 / 18% | -$9,778 / $1,988 | $26,509 / 29,644 |
| 8/13/21 door 13 | 108 / 96 | 19 / 20% | $9,437 / $11,100 | $11,917 / 10,353 |
Against random entries on the same side and hours: 20/50 beats 100%, 13/21 19%, 8/13/21 door 13 77%. The lines sit closer together (0.40 ATR between 13 and 21 at the pullback, 1.01 between 20 and 50) and cross twice as often.
**Look but don't trust:** 1h 8/13, $22,492, 41% wins, drop $4,007, beats 98% of random entries and helps next to the 20/50 (12.3 per $100), but 22 trades in 12 years, and 13/21 and 8/21 lose on 1h. 30m 8/21 ($30,290, drop $14,885) loses in 2023-24. 5m 8/13 $35,345, drop $20,899. Next is round 147.
