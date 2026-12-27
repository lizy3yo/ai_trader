# Round 139 plan (written 2026-12-25, before any result): the Breakout team on GFT Instant accounts

User: "what about instant?". Same trades, real lot steps, payout rules and picks as round 138. No exam. Rules read 2026-12-25 on help.goatfundedtrader.com; any open loss of 1% (all trades together) closes the account at once.
| Model | 3% day | Total | Days | Consistency | Split | Sale / list price 5K, 10K, 25K, 50K, 100K |
|---|---|---|---|---|---|---|
| HERO | yes | 5% trailing | 6 | 15% | 90% | 17/28, 48/107, 108/240, 161/357, 296/657 |
| GOAT | yes | 6% trailing | 5 | 15% | 80% | 49/108, 76/170, 154/343, 237/527, 396/880 |
| Premium | yes | 6% trailing | 5 | none | 80% | 67/148, 148/330, 298/663, 418/930, 666/1480 |
| Daily, 30 days | no | 3% trailing, floor = start after the first payout / 3% static | 0 | none | 60-70-80% | trailing 58, 103, 238, 412; static 88, 160, 387, 581 |
Trailing limit stops at the start balance and starts again after a payout (not Daily). First two payouts capped at 6% (HERO $5K 4%), the rest deducted. Daily: every weekday 1-3% (static 1-2%), the rest stays; leaves 0 / 0.5 / 1 / 2%.
Risk grid: gold .2 / .3 / .4 / .6, crypto .1 / .15 / .2, bots .05 / .1 / .15 / .2 / .3%. Pick on 2017-22 starts: most kept after the fee in 24 months (Daily: 30 days). No limit on losses in the pick, because a lost account costs only its fee. Read on 2023-24 starts and with losers 0.15R worse. Compared with the 2 Step GOAT $10K of round 138 ($39: $2,421, worse fills $679).
Open loss: the hourly low of all open trades together (winners count against losers) plus a loss closed in that hour.

## Result (2026-12-25, `results/round139/results.txt`, `check.txt`, `grow.txt`), 24 months, starts 2017-22 / 2023-24
- **Premium is the only good Instant.** Kept after the fee, all starts (losers 0.15R worse): $5K ($67) $1,419 ($764), $10K ($148) $2,594 ($1,097), $25K ($298) $6,439 ($2,659). First payout after about 1.8 months (2 Step GOAT $10K: 8.8). Account lost in 5% / 21% / 26% of starts, worse fills 28 / 51 / 57%.
- HERO $5K ($17) keeps $133 / $443 and GOAT $5K ($49) $161 / $476: the 15% consistency rule allows about 1-2 payouts in two years; with worse fills almost none in 2017-22. Daily loses money in every size.
- **Weak spot: the 1% open-loss rule.** Closed at 0.8% instead (spread jumps), the $5K keeps $969 and loses the account in 68% of starts; with worse fills too $244, 94% lost, 34% lose money. The $5K gold trade alone risks $30 of the $50 allowed (0.01 lot).
- Growing into a 2 Step $100K at list price ($521), 24 months: from Premium $5K bought after 9.4 months in 100% of starts, kept $11,541 on average (worse fills: 13.1 months in 77%, $1,935, middle $364); from Premium $10K 4.8 months in 95%, $19,287 (5.9 months in 74%, $2,421, middle $744). From the 2 Step $10K of round 138: 11.9 months, $8,963 (18.4 months in 62%, $421).
- Checks: a separate plain walk of Premium equals the fast version on 40 of 40 starts at $5K, $10K and $25K; at $100K it differs because the walk leaves out the $4,000 daily profit cap.
- Not modelled: GFT's spreads and lot steps, news and weekend rules. Hourly highs for the trailing limit use hourly closes (a little too kind).
