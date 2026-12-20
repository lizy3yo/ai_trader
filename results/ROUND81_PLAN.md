# Round 81 plan (written 2026-12-03, before any result): how many dollars A DAY does everything that passed make together?

The user, after round 80's gold model ($24 / $64 a month): "24 a month doesn't fit it / i want 30 per day or more". Before
searching further, measure the real gap: put every strategy that has passed on the user's $1,650 demo at the same
size ($33 = 2% a trade, fixed) and count dollars per trading day. Own design, no questions. A scoreboard, not a test:
nothing here is selected or tuned.

## Streams (stages)
- S1 = the income system the user runs (7 bots: gold trend, S&P 500 dip-buyer, Japan 225 pullback, ETH and BTC
  Keltner, US100 and US500 breakouts) - the bot backtest trade lists used by `tools/income_system.py`.
- S2 = S1 + crypto 30-minute second leg (round 53, BTC + ETH, today's XM costs).
- S3 = S2 + gold 30-minute pullback model (round 80 A, today's XM costs; a trade is skipped when 0.01 lot would risk
  more than 1.5 x $33 = $49.50, the bots' minimum-lot rule).
Every trade = R x $33, booked on the day it closes (weekend crypto closes count on the next Monday).

## Measures per period (2017-22 / 2023-24 / 2025-26) and stage
$ per trading day (total / weekdays), $ a month, trades a day, share of weekdays with >= $30, share of weeks up, worst
month, worst drop, most money at risk at once (open trades x $33). Each stream's own $ per day in 2023-26.
## The gap
Account size needed at the same 2% to average $30 a trading day in 2023-26 (= $1,650 x 30 / S3's $ per day), and how
many more streams like the crypto 30-minute leg it would take on $1,650.
Tool: `tools/round81.py` -> `results/round81/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-03, `results/round81/results.txt`): everything together = about $13-14 a trading day now (goal $30)
| Stage ($1,650, $33 a trade) | 2017-22 | 2023-24 | 2025-26 | worst month / worst drop (2025-26) |
|---|---|---|---|---|
| S1 income system (7 bots) | $9.0 a day ($195/mo) | $9.9 ($215) | $7.5 ($162) | -$514 / -$656 |
| S2 + crypto 30-min second leg | $14.0 ($303) | $12.3 ($268) | $10.3 ($223) | -$740 / -$1,126 |
| S3 + gold 30-min model | $19.6 ($425) | $13.9 ($302) | $13.4 ($289) | -$762 / -$1,077 |
- S3: 2.4-2.5 trades a day; about 1 day in 4 already makes >= $30, but the average is $13-14; weeks up 55-65%; up to
  $297 (18% of the account) at risk at once. The 2025-26 worst drop (-$1,077) is 65% of the $1,650 account.
- Per stream, 2023-26 ($ a trading day): US100 breakout $2.74, crypto 30-min leg $2.62, gold 30-min model $2.31, US500
  breakout $1.95, gold trend $1.43, BTC Keltner $1.28, ETH Keltner $0.97, S&P dip-buyer $0.28, Japan 225 $0.08.
- The gap: at the same 2% risk, $30 a day needs about a $3,600 account (x2.2); on $1,650 it needs about 6 more
  unrelated streams as good as the crypto 30-minute leg.
Status: SCOREBOARD (no test). Live bots NOT changed.
