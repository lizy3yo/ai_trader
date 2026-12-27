# Round 160 plan (written 2026-12-26, before any result): the best prop account for $40

User: "can you check what prop firm i can get for 40 dollars". GFT prices read on goatfundedtrader.com/model on 2026-12-26 (sale / list), rules on its help pages the same day:
- 2 Step GOAT $10K $39 / 78 (8% + 6%, 4% a day, 10% static; 4 good days, 14 days, 80%); $5K $22 / 37 (first two payouts at most 4%); with the 1% open-loss switch $10K $25, $5K $14 (closed at once at a 1% open loss, every phase).
- 2 Step Premium $10K, 3% a day, 10% + 5% $37 / 73, 10% + 6% $25 / 50; $5K with 5% a day $33 / 55; 7 good days a payout, any time, 85%.
- 1 Step $5K with 2% a day $34 / 57 (10%, 6% static). With 3% a day $48: over the budget. Instant Hero $5K $17 (15% consistency, round 139: poor), not tested.
Others: FundedNext Stellar Lite $5K about $33 (8% + 4%, 4% a day, 8%, at most 3% open risk; bots may need a paid extra, MT5 not confirmed): exam tested with the same engine. FundingPips and Maven block automated reading, only review sites seen.
Mixes: exam with the six, the seven or all nine (round 159), sizes 2 / 2.5 / 3%; after passing the seven or all nine at .75 / 1 / 1.25%. Sizes rounded to whole smallest lots at today's stop sizes (`round159/small.py`), a smallest lot over 1.5x the wanted risk is skipped, as the bots do.
Pick per account on starts 2017-22: most kept on average 12 months after buying (fee off, one account); read starts 2023 on, and losers 0.15R worse.

## Result (2026-12-26, `results/round160/results.txt`, `months.py`)
| Account | Passed in 3 / 6 / 12 months, starts 2023 on | Failed | Kept at 12 months, average (losers 0.15R worse) | At 24 |
|---|---|---|---|---|
| **2 Step GOAT $10K, $39** | 22 / 78 / 100% | 0% | **$959 ($253)** | $2,697 |
| 2 Step Premium $10K, $37 | 17 / 66 / 86% | 14% | $744 ($120) | $2,091 |
| 2 Step Premium $10K, $25 | 17 / 61 / 83% | 16% | $694 ($129) | $2,018 |
| GOAT $10K with 1% open loss, $25 | 0 / 22 / 75% | 25% | $471 (-$7) | $2,300 |
| 2 Step GOAT $5K, $22 | 28 / 88 / 100% | 0% | $121 ($32) | $405 |
| Premium $5K 5% day, $33 | 36 / 96 / 100% | 0% | $92 ($6) | $381 |
| 1 Step $5K 2% day, $34 | 43 / 68 / 68% | 32% | $83 ($6) | $231 |
FundedNext Stellar Lite $5K about $33: exam 32 / 93 / 100%, 0% failed; payouts not modelled.
- **Pick: 2 Step GOAT $10K at $39.** Exam: gold $75, ETH $34, US100 $34, US500 $46, First push $20, Crossover $52. After passing all nine: gold $38, BTC $17, ETH $11, US100 $17, US500 $14, 20/50 $13, First push $10, 50 Line $24, Crossover $52. Payouts reach $287 (a 1 Step $100K at the sale price) by about month 7 (13 with clearly worse fills).
- Bought on January 1 of 2017 to 2026: $737 kept on average in the first year, 2017 failed. 2026 starts (January to August): 0% passed within 3 months, 79% by November 26, 3% failed.
- Not modelled: GFT lot steps, spreads and news rules; stop sizes vary, a smallest lot is taken at its usual risk. Philippines acceptance not found on their help pages.
- 2026-12-27, user: "is it better to buy or just trade that 40 dollars?" (`forty.txt`, starts 2023 on, 12 months, clearly worse fills in brackets): $39 2 Step $10K average +$959 (+$253), no money back 1% (37%); $40 on an own account with the smallest lots of US500 + ETH breakout +$50 (+$2), down to about $10 in 0% (33%); First push alone or five strategies: down to about $10 in 71-72% (89-92%); nine strategies if sizes could shrink to fit +$30 (+$19).

## $100 budget (2026-12-27, user: "what about a 100 dollar account?"; `results100.txt`, `hundred.txt`), prices of 2026-12-26, starts 2023 on, 12 months, clearly worse fills in brackets
- **2 Step GOAT $25K at $88: 97% passed in 6 months, 0% failed, $2,412 kept ($837; nothing back 21%), middle 3.7 months to pass.** 1 Step $25K 2% day $82 $2,135 ($683), 9% failed; Premium $25K $95 $1,791 ($471); 1 Step $10K $70 $1,036 ($273); 2 Step Promo $100K $99 $4,741 ($779, nothing back 82%), 14% failed and 37% lost after passing.
- Own account with $100, smallest lots: US500 + ETH breakout +$50 (+$7), with 50 Line Bitcoin +$91 (+$28, down by half at some point 13 / 28%); First push alone or five strategies go down by half in 57-58% (86-87%).
- $25K bought on January 1 of 2017 to 2026: $1,991 kept on average in the first year, 2017 failed. 2026 starts (January to August): 6% passed within 3 months, 71% by November 26, 29% failed (the $10K: 3% failed, its smallest lots keep the trades smaller).
- 2026-12-27, user: "100 dollar with the bots that we have" (`bots100.py`, the bots' own backtests and their 2% size with the 1.5x smallest-lot rule): only US500 breakout (59% of its trades since December 2025) and ETH breakout (all) fit $100; US100 1%, the other seven none. Both together, 12-month starts January 2023 to November 2025: average +$68, middle +$48, worst -$5, best +$162; losers 0.15R worse: +$33, worst -$35. December 2025 on, starting-size trades only: US500 +$31, ETH -$5.
- 2026-12-27, user: "cant we trade it at the lowest lot then? for each?" (`lowlot.txt`, `lowlot2.txt`: always the smallest lot, no size limit, today's stop sizes, margin at 1:100, open losses not counted; 12-month starts January 2023 to November 2025; losers 0.15R worse in brackets). All ten on $100: average +$1,303 (+$479), middle +$1,678 (-$93), under $20 at some point in 37% (63%), $80 or more lost at the end in 29% (51%); of the January 1 starts 2017-2026, 4 of 10 lost nearly everything and 7 of 10 fell below $20. Four calmer bots (US500, ETH, 50 Line Bitcoin, dip-buyer; chosen after seeing results): +$179 (+$91), worst +$40 (-$97), half gone at some point 6% (31%); with 20/50 Gold +$343 (+$227), under $20 in 14% (26%).
