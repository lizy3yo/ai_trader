# Round 145 plan (written 2026-12-25, before any result of this round): a 20/50 crossover on the 4h too, entry still on the 15m

User: "what about the 4h should have a crossover also 20/50 but we still enter in the 15m". Gold, March 2015 to November 2026, minute data, today's XM costs, $750 a trade, 15m entry rule, hours, stop and 5R target unchanged, one trade at a time.
**BASE (now)** = 4h close on the right side of the 4h 200, and the 4h 20 on the right side of the 4h 50. So a 4h crossover has always happened, but it may be old. "Age" = finished 4h candles since that crossover.
**On top of BASE (13):** age at most 5 / 10 / 20 / 30 / 60 candles; only the first 1 / 2 / 3 15m setups after each 4h crossover; WALL4 = no 4h body past the 4h 50 since the 4h crossover (the 15m wall rule on the 4h); PULL4 = the 4h also pulled back: a 4h body moved wholly past its 20 after the crossover and one of the last 3 / 6 finished 4h candles has its body back at the 4h 20; STACK = 4h 50 also on the right side of the 200; ORDER = the 15m crossover came after the 4h crossover.
**Instead of the 200 (9):** only the 4h 20/50 decides the side, out when the 4h 20/50 crosses back: any age; age at most 10 / 20 / 30 / 60; first 1 / 2 / 3; WALL4.
Old crossovers (age over 30 / 60) are shown as the opposite group, not as candidates.
Periods 2015-16 / 2017-22 / 2023-24 / 2025-26; the same on 10m, 20m, 30m.
**A version replaces BASE only if** it makes at least as much per $ of worst drop AND at least as much money at the risk that gives BASE's drop, money in all four periods, better per $ of drop than BASE on 10m + 20m + 30m together, neighbours in age or count agree, and its average trade beats 95% of random picks of the same number of BASE signals. 22 versions: one good number is not enough.
Tool `tools/round145.py`.

## Result (2026-12-25; `results/round145/15m.txt`, `read.txt`)
**0 of 22 pass. Rule unchanged:** it already needs the 4h 20 on the right side of the 50; asking for a fresh 4h crossover loses good trades. Second calculation of 120 signals (age and 4h wall): identical.
| $750 a trade | Trades | Wins | Total | Drop | Per $100 of drop |
|---|---|---|---|---|---|
| **BASE** | 182 | 30% | $103,537 | $7,241 | 10.1 |
| Age at most 5 / 10 / 20 / 30 / 60 | 18 / 30 / 45 / 63 / 103 | 22-34% | $3,856 / 16,777 / 26,909 / 26,654 / 76,050 | $8,409 / 3,072 / 5,432 / 8,608 / 8,478 | 0.3-6.4 |
| First 1 / 2 / 3 setups | 103 / 129 / 149 | 26 / 30 / 30% | $40,440 / 73,976 / 85,124 | $6,275 / 7,029 / 5,397 | 4.6 / 7.5 / 11.2 |
| WALL4 | 74 | 30% | $40,563 | $7,712 | 3.7 |
| PULL4 3 / 6 | 63 / 88 | 35 / 28% | $48,377 / 42,969 (both lose in 2023-24) | $7,223 / 9,786 | 4.7 / 3.1 |
| STACK / ORDER | 160 / 168 | 30% | $89,019 / 96,615 | $7,241 / 6,501 | 8.7 / 10.5 |
| 4h 20/50 without the 200 | 209 | 29% | $103,720 | $10,122 | 7.3 |
Closest: first 3 and ORDER have a smaller drop, but their average trade beats only 21% and 66% of random picks, random removal of as many signals gives the same or better in 11% and 29%, and on 10m + 20m + 30m both make less than BASE. No pattern by age: 0-5 candles $117 a signal, 6-10 $1,002, 11-20 $499, 21-30 -$193, 31-60 $908, over 60 $357. Middle age 53 candles, about 2 weeks. Dropping the 200 adds 27 trades and $183 for $2,881 more drop. Next is round 146.
