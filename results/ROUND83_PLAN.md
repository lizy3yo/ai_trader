# Round 83 plan (written 2026-12-03, before any result): my own risk engine for $1,000 at up to 10% a trade

The user: "i am fine in 10% risk in a 1000 dollar account as long as it is good and lose small / tailor it / use your
full capabilities". Goal $30 a trading day. Round 81: every passed stream together makes ~0.41R a trading day; at $100
a trade that is ~$41 a day, but the worst drop would be ~3x round 81's (-$1,077 at $33) = far more than $1,000. So the
new part is the RISK ENGINE: how much each trade risks, how much may be open at once, when to stop for the day, when
to shrink, which stream to pause. Chosen on 2017-22 only, then reported unchanged on 2023-24 and 2025-26.
Own design, no questions. Account $1,000 (fixed base: $ amounts are % of $1,000, not compounded).

## Streams (trade lists, each trade's R at today's XM costs where the stream is a research rule)
The income system's 7 bots (gold trend, S&P dip-buyer, Japan 225, ETH / BTC Keltner, US100 / US500 breakouts), the
crypto 30-minute second leg (round 53), the gold 30-minute pullback model (round 80 A) and every round 82 stream that
passes. The gold model's 2017-22 trades are CROSS-FITTED (the model for 2017-18 is trained on 2019-22, etc.) so the
engine is not chosen on trades the model was fitted to; 2023-26 uses the model trained on all of 2017-22.
Minimum lot: a trade is skipped if 0.01 lot would risk more than 1.5 x the intended $ (gold model: its stop in $ an
ounce; gold trend $32, S&P $17, BTC Keltner $17, US100 $8, US500 $5, Japan 225 $2, ETH $2; crypto legs <= $30).

## Engine settings (96 combinations)
- Risk per trade r: 2.5% / 5% / 7.5% / 10% of $1,000 ($25 / $50 / $75 / $100).
- Open-risk cap: total risk of open trades at most 10% / 20% / 30% of $1,000 (new trades skipped beyond it).
- Day stop: none / no new trades for the rest of the New-York day once that day's closed result is <= -10% ($100).
- Shrink: none / half risk while the account is more than 10% below its peak (back to full at a new peak).
- Hot hand: none / a stream trades only if the sum of its last 10 signals' R (taken or not) is >= 0.
## Choice rule ("good and lose small"), 2017-22 only
Allowed if worst month >= -$200 (-20%) and worst drop >= -$300 (-30%). Among allowed, highest $ per trading day.
Also shown: the highest $ a day with no loss limit (what pure 10% would do) and its worst drop.
## Reported unchanged on 2023-24 and 2025-26
$ a trading day, $ a month, days >= $30, weeks up, worst month, worst drop. "Holds" if 2023-26 $ a day > 0, worst month
>= -$250 and worst drop >= -$400.
## Ruin check
Daily results of the chosen engine 2017-2026, block bootstrap (20-day blocks), 5,000 one-year paths: chance of
falling 50% below $1,000 at some point, chance the year ends up, median and bad-case (10th percentile) year, chance
of averaging >= $30 a trading day.
Tool: `tools/round83.py` -> `results/round83/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-03, `results/round83/results.txt`): FAILED - no engine setting "loses small"
Streams: income system 7 bots + crypto 30-min second leg + gold 30-min model (2017-22 cross-fitted); round 82 added
none. 6,290 trades.
- 0 of 96 settings kept the 2017-22 worst month >= -$200 and worst drop >= -$300. The day stop, the shrink after a
  drop, the hot-hand pause and the open-risk cap all cut losses, but they cut profits as much or more.
- Plain 10% a trade ($100): **$30.52 a trading day ($663 a month) in 2017-22 - but worst month -$1,266 and worst
  drop -$2,759 on a $1,000 account** (the account would have been wiped out).
- After the verdict (information only): the best 2017-22 setting for each worst-drop limit, reported on 2023-26:
| Limit on the 2017-22 worst drop | Setting | 2017-22 | 2023-26 | One-year chance of falling to $500 |
|---|---|---|---|---|
| -$300 / -$500 | none possible | - | - | - |
| -$750 / -$1,000 | $25 a trade, 20% open cap | $10.50 a day, drop -$738 | $10.14 a day, worst month -$578, drop -$790 | 7% |
| -$1,500 | $50 a trade, 30% cap, day stop | $21.33 a day, drop -$1,455 | $18.49 a day, worst month -$1,172, drop -$1,649 | 22% |
  Smallest drop of all 96: $25 a trade, 10% cap, shrink + hot hand: $4.75 a day, drop -$608.
- In plain words: the passed strategies win only a little per trade and go through long losing stretches together
  (about 25-30 trades' worth of risk in the worst one), so on $1,000 any size that pays $30 a day can wipe the
  account, and any size that loses small pays $5-10 a day. Lose-small at $30 a day needs better strategies (more edge
  per trade, shorter losing runs) or a bigger account.
Status: FAILED (0 of 96 allowed). Live bots NOT changed.
