# Volatility breakout with re-arm after a stop (written 2026-11-28, before any result)

Why: the US100 / US500 breakout is our best day trade, but it trades only ~16 times a month (one a day at most).
If a trade is stopped out at the open, price is back where the day started and both levels are still valid. Re-arming
them could add trades on the one rule that works, without a new idea to overfit.

## Rule
Exactly the bot rule (`bot/strategies/nq_vbo.py`): 09:30 NY open +/- 0.5 x yesterday's session range, first touch ->
trade, stop at the open (cap 2 x unit), no target, flat 15:55. New: after a stop-out, from the next minute on, the next
touch of either level opens a new trade with the same stop rule. At most 3 trades a day. Nothing else changes; no choice
is made (no grid), so there is nothing to tune.

## Gates (per market, US100Cash and US500Cash; scored on the EXTRA trades, the 2nd and 3rd of a day, alone)
1. BUILD 2017-22: average > 0 and per-day t >= 2.
2. CHECK 2023-24 > 0 and EXAM 2025-26 > 0.
3. Next-minute fill and double spread over 2017-26 both > 0.
Passes -> the bot gets a "re_arm: 3" option and the income-system numbers are redone. Fails -> stays one trade a day.

## Result (2026-11-28, `tools/vbo_rearm.py` -> `results/daytrade/vbo_rearm.txt`): FAILED, stays one trade a day
Re-arming adds ~3.7 trades a month per market.
US100 extra trades: build +0.077 (t 1.1), check +0.121 (t 0.8), exam +0.170 (t 1.4); next-minute fill +0.105, double
spread +0.052 -> positive everywhere but build t < 2 -> FAIL (the 2nd trade alone: +0.11 / +0.20 / +0.21, t 1.1-1.7: watch).
US500 extra trades: build -0.171 (t -2.9), check +0.389, exam +0.158; next-minute fill -0.031 -> FAIL.
The 3rd trade of a day loses on both. First trades unchanged (US100 +0.120 / +0.145 / +0.104).
