# Round 59 plan (written 2026-12-01, before any result): crypto catch-up trade (one coin's second leg buys the other coin)

BTC and ETH usually move together, but one often runs first. When one coin's breakout is already 2 ATR under way (its
second-leg signal) while the other coin has NOT broken out yet, buy the lagging coin and expect it to catch up. Daily
lead-lag between markets failed (2026-11-29) and ETH-vs-BTC spread trades failed (rounds 38-39); this is an intraday
catch-up trade triggered by a proven move, not tested before. Own design, no questions. XM minute data, New-York-clock
bars, today's XM costs and swaps.

## Rule
Leader signal: the round 53 / 51 second-leg signal on the leader coin (Keltner EMA24 + 2 ATR base, a close >= base entry
+ 2 ATR while the base trade is open). Condition: the lagging coin's last close on the same bar size is BELOW its own
EMA24 + 2 ATR band (it has not broken out). Trade: buy the lagging coin at its first minute after the signal; stop 3 x
ATR24 of the lagging coin's bars; exit when the leader's base trade ends (or the stop). One trade per leader base trade.
1R = the stop; $ = R x $33.

## Candidates (4): BTC leads -> buy ETH, ETH leads -> buy BTC, each on 30-minute and 2-hour bars.
## Pass (each candidate) - as round 53 (single traded coin, so "both coins positive" is dropped)
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, beats >= 95% of 200 random-timing
   draws.
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round59.py` -> `results/round59/results.txt`.

## Result (2026-12-01, `results/round59/results.txt`): 0 of 4 pass
| Candidate | 2017-22 | 2023-24 | 2025-26 | Beats random |
|---|---|---|---|---|
| BTC leads -> buy ETH, 30-minute | 109 trades, +0.05R, $2/mo, t 0.27 | +0.05R, $3/mo | +0.29R, $17/mo | 89% |
| BTC leads -> buy ETH, 2-hour | 39, +0.40R, $7/mo, t 1.09 | +0.11R | +1.51R (9 trades) | 80% |
| ETH leads -> buy BTC, 30-minute | 100, 0.00R | -0.13R | +0.11R | 50% |
| ETH leads -> buy BTC, 2-hour | 30, +0.64R, $9/mo, t 1.32 | +1.21R | -0.06R (7 trades) | 98% |
- In plain words: when one coin is already running and the other has not moved, the laggard does not reliably catch up
  (it is often lagging for a reason). Too few and too random trades to trust.
Status: FAILED (0 of 4). Live bots NOT changed.
