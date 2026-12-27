# Round 127 plan (written 2026-12-24, before any result): the by-hand set on a GFT 1 Step $100K

User: "can we have a 1 step tho?". Rules read 2026-12-24 from help.goatfundedtrader.com/1-step.html (updated 2 Dec 2026): target 10%, one phase, day loss 3% from the higher of balance and equity at 5 pm New York, 6% static,
3 days of +0.5%; funded as the 2 Step GOAT (80% split, 3% fee, 14 days, 4 days of +0.5%, first two at most 6%, $4,000 day cap, best win >= worst loss, 1% open loss = 60 / 40 / 20% / closed) but still 3% a day and 6% in total.
2 Step GOAT unchanged since round 126. The site does not show clearly which price belongs to the 1 Step.
Set A (2 ATR stops), engine of round 126 with the rules as input; must reproduce round 126 on the 2-step rules. Risk a trade: gold 0 / 0.2 / 0.3 / 0.4 / 0.5 / 0.6 / 0.75%, crypto 0 / 0.05 / 0.1 / 0.15 / 0.2%. Starts monthly 2017-01 to 2025-11.
Pick on starts 2017-22: exam = highest pass rate within 24 months among failed <= 5% (ties: faster); funded = most paid among lost <= 5%. Read on 2023-25: usable if pass >= 80% and lost <= 10%. Stress: losers 0.15R worse.
Compare with the 2-step ($750 gold / $200 crypto) also from the day of buying: money paid to the user in the first 24 months, exam time and failures included, starts to 2024-11.
Separate plain replay checks random starts. Tool `tools/round127.py` -> `results/round127/`.

## Result (2026-12-24, `results/round127/results.txt`, `results_stress.txt`, `check.txt`, `compare.txt`)
- Check: 2-step rules reproduce round 126 on 150 of 150 random starts; 1-step rules equal the separate plain account on 150 of 150 (exam and funded, all kinds of endings seen).
- **Exam, picked on 2017-22: gold 0.60%, crypto 0.15% ($600 / $150): pass 79 / 97%, failed 0 / 0%, 10.2 / 9.1 months: usable by the plan.** Stress 76 / 94%, failed 10 / 0%.
- Funded pick by the plan (gold 0.75%, crypto 0.15%) **FAILS** later: 31% of accounts lost (worst day 3.01% against 3%). Same risk as the exam ($600 / $150, chosen after seeing that): $538 / $751 a month, none lost; stress $494 / $654, none lost.
- 2-step at $750 / $200: pass 78 / 91%, 13.3 / 10.4 months, $648 / $923 a month, none lost.
- First 24 months from buying, exam time included: 1 Step $5,480 / $9,736, 2 Step $5,084 / $9,969 on average (2017-22 / 2023-24 starts); nothing paid 28 / 0% against 39 / 4%. **About equal money; the 1 Step pays sooner, the 2 Step pays more later.**
- Room: worst day 2.53% of 3%, worst drop **$6,844, more than the $6,000 limit** (closed trades, whole history; first logged as $5,242, a bug that added trades in opening order). No monthly start failed, but one started at that top would have. Crypto at 0.2% fails 25% of the 2017-22 exams (day limit).
- Price of the 1 Step $100K not confirmed: the site shows $99 / $239 / $478 without a clear label; the 2 Step card says $478 with a code for 45-50% off. Also in the rules: no VPS, only self-made EAs, no hedging.

Speed (`results/round127/speed.txt`, user: 'why would it take at least a year'):
- 588 trades in 119 months = 4.9 a month
- 1 Step gold $600 crypto $150 (96 starts): passed within 3 / 6 / 12 / 24 months 3 / 12 / 48 / 84%, failed 0%, middle 10.2, fastest 1.4, slowest 23.9 months
- 1 Step gold $750 crypto $200 (96 starts): passed within 3 / 6 / 12 / 24 months 5 / 21 / 45 / 60%, failed 31%, middle 7.5, fastest 1.4, slowest 23.3 months
- 1 Step gold $1,000 crypto $300 (96 starts): passed within 3 / 6 / 12 / 24 months 9 / 33 / 48 / 56%, failed 41%, middle 5.4, fastest 1.2, slowest 23.7 months
- 1 Step gold $1,500 crypto $500 (96 starts): passed within 3 / 6 / 12 / 24 months 19 / 30 / 33 / 33%, failed 67%, middle 2.9, fastest 0.9, slowest 8.1 months
- 2 Step gold $750 crypto $200 (96 starts): passed within 3 / 6 / 12 / 24 months 0 / 4 / 32 / 82%, failed 0%, middle 13.2, fastest 3.4, slowest 23.2 months
- 2 Step gold $1,000 crypto $300 (96 starts): passed within 3 / 6 / 12 / 24 months 1 / 10 / 40 / 53%, failed 33%, middle 8.2, fastest 2.2, slowest 23.2 months
- 2 Step gold $1,500 crypto $500 (96 starts): passed within 3 / 6 / 12 / 24 months 4 / 24 / 38 / 38%, failed 61%, middle 5.1, fastest 1.8, slowest 10.6 months
## Follow-up (2026-12-24, user: "cant we just increase the risk tho?", written before its result)
The three setups alone on the 2 Step, small steps: gold 0.75 / 0.8 / 0.85 / 0.9 / 0.95 / 1%, crypto 0.2 / 0.225 / 0.25 / 0.275 / 0.3%, same risk in exam and funded, plain and stress. All shown; a step up counts only if nothing fails or is lost in either era. `results/round127/higher.py`.
Result (`higher.txt`): **crypto can go to $250, gold should stay at $750.** $750 / $250: pass 79 / 97% in 11.2 / 9.5 months, funded $743 / $969 a month (against $648 / $923 at $200), nothing failed or lost; stress $642 / $762, 6% of early exams failed.
Worst day 3.85% of 4%, worst drop $9,401 of $10,000 ($8,724 at $200). Crypto $275: 26% of early exams fail (4.23% day). Gold $800-850 passes the plain rule ($762 / $1,029 at $800 / $250) but under the stress 15-74% of funded accounts are lost,
because a stop reaches the 1% open-loss line; gold $900 loses 15% even in the plain test and $1,000 all of them.
