# Income system: the proven edges combined for steady monthly income (written 2026-11-27, before any result)

User: "make your own strategy ... that will generate a solid income per month". New single-rule searches keep failing on
fresh data, so the system is built from the 7 strategies that already hold up, and its NEW part is the portfolio risk
rules, chosen on 2017-2022 and confirmed on 2023-2026 (never tuned there).

Strategies (bot backtest trade lists, XM costs): gold trend breakout (config.yaml), S&P 500 dip-buyer
(config_us500_rsi2.yaml), Japan 225 pullback (config_jp225_pullback.yaml), crypto Keltner ETH and BTC
(config_eth_keltner.yaml, config_btc_keltner.yaml), US100 and US500 volatility breakouts (config_nq_vbo.yaml,
config_spx_vbo.yaml). Each trade's result in R (multiples of its risk) is replayed on one shared account.

## Variants (decided now)
V1 every strategy 2% of the account per trade (the earlier portfolio).
V2 1.5% each, but the two pairs that move together share risk: US100 + US500 1% each, ETH + BTC 1% each.
V3 = V2 plus a cap: no new trade if the risk already open (sum of open trades' risk) is >= 6% of the account.
V4 = V3 with 1% for every strategy (pairs 0.5% each), cap 4%.
Minimum-lot rule as before (a strategy only trades once the account can size its smallest lot within 1.5x its risk).

## Choice rule (on BUILD 2017-2022, fixed-size dollars on a $1,000 account)
Score = average monthly profit divided by the size of the worst month (bigger is better), and at least 60% of months
positive. The best-scoring variant is THE income system. Then reported unchanged on 2023-2026 and on the full period:
average / median / worst month, months positive, worst drop, and monthly dollars for $500 to $5,000 accounts.

## Result (2026-11-27) - `results/income_system.txt`
BUILD 2017-22 ($1,000, fixed size): V1 (2% each) avg $107/month, worst -$249, 69% of months up, score 0.43 = CHOSEN.
V2 / V3 (1-1.5%, pairs shared, 6% cap): $44/month, worst -$130 (score 0.34; at $1,000 the lower risk also locks BTC and
the index bots out by minimum lot); V4 (0.5-1%): $13/month (0.36).
V1 unchanged on 2023-2026: avg $96/month, median $102, worst -$312, 66% of months up. Full 2017-2026: $102/month,
EVERY YEAR POSITIVE (+$622 to +$1,862 a year on $1,000). By account size: $500 ~$41, $1,000 ~$102, $1,500 ~$154,
$2,000 ~$230, $3,000 ~$344, $5,000 ~$574 a month; worst month about -31% of the account; worst drop -29%.
Launcher: run_income_system.bat (all 7 bots; set capital.allocated in every config to the account size).
