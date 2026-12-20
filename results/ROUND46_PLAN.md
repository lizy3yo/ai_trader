# Round 46 plan (written 2026-12-01, before any result): the crypto Keltner bot's rule on other bar sizes

The live crypto bots (Keltner EMA24 +- 2 ATR breakout, long only, exit after a close back under the middle, 3-ATR stop)
run on 4-hour bars; round 9 found 1-hour bars lose. Other bar sizes were never tested. A second bar size that also
works would add trades next to the live 4-hour bots. Own design, no questions. Markets: BTCUSD, ETHUSD (XM minute data;
bars on the New York clock, as rounds 32-37).

## Candidates (5)
The same rule on 2-hour, 6-hour, 8-hour, 12-hour and daily (24-hour) bars, long only. Entry at the next bar's first
minute (ask), exit at the next bar's open after a close below the middle, 3-ATR stop checked every minute. Today's XM
costs and swaps. 1R = the 3-ATR stop; $ = R x $33. The 4-hour version is shown for reference (not a candidate).

## Pass (each candidate)
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both coins positive, beats >= 95%
   of 200 random-timing draws (each trade copied on a random day within +-60 days at the same clock time, long, same
   stop as a share of price, held as long).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Also shown: monthly correlation with the 4-hour version and the two together. Lot-size check for any pass.
Tool: `tools/round46.py` -> `results/round46/results.txt`.

## Result (2026-12-01, `results/round46/results.txt`): 3 of 5 pass the gate - but it is the SAME edge as the live bots
| Bars | 2017-22 | 2023-24 | 2025-26 | Monthly corr with 4h | Beats random |
|---|---|---|---|---|---|
| 2-hour | +0.58R, $117/mo, t 4.62 | +0.28R, $76/mo | +0.02R, $5/mo | 0.84-0.92 | 100% |
| 4-hour (live rule, reference) | +0.89R, $89/mo, t 3.82 | +0.59R, $77/mo | +0.10R, $13/mo | - | 100% |
| 6-hour | +1.02R, $69/mo, t 4.12 | +1.00R, $88/mo | +0.06R, $5/mo | 0.93-0.97 | 100% |
| 8-hour | +1.00R, $58/mo, t 3.68 | +0.73R, $54/mo | +0.18R, $11/mo | 0.85-0.96 | 98% |
| 12-hour (fail, t 1.90) | +1.47R, $60/mo | +0.90R, $45/mo | +0.06R, $3/mo | 0.66-0.92 | 100% |
| daily (fail, t 1.29) | +6.40R, $126/mo | +0.92R, $25/mo | +0.08R, $2/mo | 0.22-0.79 | 86% |
- Good news: the crypto trend edge is not a 4-hour fluke - it holds on 2- to 12-hour bars (robustness check of the live bots).
- But the passes move with the live 4-hour bots (monthly correlation 0.84-0.97), so they add the same risk, not a new
  income stream; together with 4h: 2025-26 only $18-23 a month with month-end drops of -$693 to -$1,379.
- Like the live bots, every version earned little in 2025-26 ($3-13 a month).
- Lot check at $33 a trade (2025-26): BTC 0.01 lot risks ~$22 (2h), ~$41 (6h / 8h); 19% (6h) / 33% (8h) of BTC trades
  would be too big (> $49.5); ETH fine.
Status: PASS of the pre-registered gate, kept as a robustness confirmation of the live crypto bots, NOT as a new bot.
No bot written, live bots NOT changed.
