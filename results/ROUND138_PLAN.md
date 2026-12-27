# Round 138 plan (written 2026-12-25, before any result): the cheapest GFT account for several setups, and growing from it

User: "so whats the ideal then for that the cheapeast one, so i can use that to scale also". Set = the Breakout team they run on demo (gold / BTC / ETH breakout, US100 and US500 breakout, S&P dip-buyer; round 131).
Accounts (sale / list price, read 2026-12-25): 2 Step GOAT $5K 22/37, 10K 39/78, 25K 88/176, 50K 173/346, 100K 261/521; 1 Step with 3% day 48/80, 70/140, 120/240, 170/340, 287/573; 2 Step Promo $100K $99 (10% + 5%, 3% day, 8% static, funded: floor moves to $100K at the first payout, 40% consistency, $2,000 a payout, the rest stays).
Stricter than rounds 126-131: real XM lot steps per account size at today's prices (GFT's own lot steps not known), profit over the first-two-payout cap (6%, 4% on the 2 Step $5K) is deducted, a payout needs $100 or more, a weekday and an hour with no open trade.
Risk grid (% of the account): gold .4 / .6 / .75, crypto .15 / .2 / .25 / .3, bots .1 / .2 / .3 / .4; Promo also asks for a payout only with 0 / 2 / 4% left over. Pick on 2017-22 starts: most paid in 24 months from buying among risks with failed <= 5% and lost <= 5% (none: lowest failed + lost). Read on 2023-24 starts, and with losers 0.15R worse.
Growing: payouts buy the next account at LIST price as soon as they cover it, older accounts keep running; 24 and 36 months; money in = the first fee only. Paths: 5K>25K>100K, 10K>100K, 25K>100K, Promo alone, 100K alone, and 2 Step or 1 Step.
Check: plain hour-by-hour walk on random starts must agree with the fast version.

## Result (2026-12-25, `results/round138/results.txt`; 60 random exams against a plain walk: 0 different)
Growing test, 24 months from buying, kept after fees on average (losers 0.15R worse in brackets):
| Account | Sale fee | Kept | First payout, months | Lost money |
|---|---|---|---|---|
| 2 Step GOAT $5K | $22 | $1,020 ($291) | 9.2 (15.6) | 0% (19%) |
| **2 Step GOAT $10K** | **$39** | **$2,421 ($679)** | 8.8 (13.7) | 0% (11%) |
| 1 Step $10K | $70 | $2,107 ($718) | 7.2 (12.0) | 3% (19%) |
| 2 Step GOAT $100K | $261 | $25,529 ($6,354) | 7.9 (12.6) | 0% (11%) |
| Promo $100K | $99 | $11,721 ($2,425) | 13.5 (23.3) | 0% (47%) |
- **Cheapest that makes sense: 2 Step GOAT $10K** (gold $60, crypto $20, index bots $40). The $5K skips 23% of the crypto and 8% of the index trades because the smallest lot is too big, and caps the first payouts at 4%.
- Growing $10K > $100K from payouts (list price $521): reached after 11.9 months in all starts, worse fills 18.4 months in 62%; kept $8,963 ($421) in 24 months, $29,419 ($1,922) in 36.
- GFT's own scaling: +15% size after 4 payouts and 2 months, on request.
- Worse fills cut most accounts by 55-80%: the two index bots decide it. The live demo has to show the fills first.
- Not modelled: GFT's lot steps and spreads, news and weekend rules, the 2-day trading pause at a payout. The bots were picked on this same history.
**Exam speed, 1 Step $10K (user: "why 6 months tho?", `speed.txt`), losers 0.15R worse in brackets:** 0.5x risk 100% passed, 11.0 months (86%, 16.2); **1x (gold $75, crypto $20, index $30) 99%, 5.7 months (84%, 8.0)**; 1.5x 81%, 3.1 (68%, 4.2); 2x 67%, 1.8 (40%, 1.4); 3x 40%, 1.0 (29%, 1.0). The team makes about $187 a month at 1x ($110), so $1,000 takes 5-6 months. Fee per pass at $70: 1x $71, 1.5x $86, 2x $104 ($83, $103, $175).
