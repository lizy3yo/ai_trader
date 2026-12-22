# Round 114 plan (written 2026-12-20, before its numbers): what does $20 a trading day take?

User: "i dont like that lets go with 20 dollars per day". No new strategy is tested; this sizes bots that already passed. $20 x 5 days = about $435 a month.
Sets: A crypto Keltner + gold trend (3 bots); B = A + add-to-winners (the risk-taker's 5 bots); C income system (7 bots); D = C + add-to-winners + gold playbook (all bots that
exist as configs; the crypto 30-min leg is left out, there is no bot for it). Trades: the bots' own backtests (add-ons: round 110 research trades), scored in R, same $ risk on each.
For each set: $ a trading day per $1 risked in 2017-22 / 2023-24 / 2025-26; the $ a trade needed to average $20 a day at the 2023-26 pace and at the 2025-26 pace; then on
$1,650, $3,000, $5,000, $8,000, $10,000 and $15,000: worst month, worst drop, and one-year odds (4,000 random years made of 8-week blocks from 2023-26, and from 2025-26) of ending
down and of losing half / 80% of the account. "Sensible" = chance of losing half the account <= 5% in both pools. Closed trades only, fixed $ a trade, no compounding.
Tool: `tools/round114.py` -> `results/round114/results.txt`.

## Result (2026-12-21): $20 a day is reachable on paper with all ten proven bots, but it risks most of a $1,650 account
- **Needed per trade for $20 a day at the 2023-26 pace** (on $1,650): A crypto + gold $187 (11.3%), B risk-taker set $124 (7.5%), C income system $79 (4.8%), D all ten $49 (3.0%).
  D needs the least risk because it makes the most trades.
- **As built** (`asbuilt.py` -> `asbuilt.txt`: ten configs' own backtester trades, real lot steps): 3% gave $17.06 a day, so the level was set to 3.5% = $57.75 a trade:
  $16.70 / $22.22 / $21.44 a trading day (2017-22 / 2023-24 / 2025-26); 2023-26 month avg +$475, middle +$291, 67% up, best +$4,086, worst -$741 (each month started at $1,650).
- **Danger** (`stress.py` -> `stress.txt`, fixed $57.75): worst drop 2023-26 $1,695, more than the whole $1,650. Chance of losing half in a year 20-23% on $1,650, 4-7% on $3,000, 0-1% on
  $5,000. Sized as a share of the balance (as the bots do), the middle year's worst drop is 59-64%.
- **If every live trade is 0.05R ($2.90) worse:** $16.65 a day in 2023-26, lose half 33-36% on $1,650. 0.10R worse: $10.18 a day, lose half 50-54%.
- 40% of days up, 49% down. Up to 9 trades open at once ($520 at risk at their stops); usually 2.
- Growing-account replays ($1,650 to $56,912 from 2025) are not believable as a forecast: they compound past luck and the bots were picked on this history.
- The US100 / US500 trades are the saved lists; a fresh run gave the same counts (1,890 / 1,886).
## Built (demo only, not started, not tested on live MT5)
`config_day20_*.yaml` x 10 (magics 620141-620150, 3.5% of the whole balance, per-bot daily stop $165; only capital / risk / journal settings differ from the source configs), launcher
`run_20_a_day.bat`. Do not run with any other bot set. Existing bots and configs unchanged.
