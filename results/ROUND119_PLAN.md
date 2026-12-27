# Round 119 plan (written 2026-12-24, before any result of this round): the user's own way of trading - 4-hour trend, lower-timeframe EMA crossover entry

User (with a 4h chart, 20 EMA green / 50 EMA yellow): "here how i trade: i see the trend and the crossover of it, the higher timeframe 4h is in a downtrend (LH LL), and look for an
entry in the lower time frame. this is a 50 and 20 ema. check all the crossover emas also as well as the 8 13 21."
Done before: plain crosses on one timeframe (99, 116: fail), HH/LL structure + higher-timeframe structure (101: fail), gold 4h 8/13/21 trend + 30-minute pullback (90: passed, it is the gold
playbook bot). New: 4h EMA trend AND 4h structure AND pullback, then a crossover on 15m / 30m / 1h.

## The rules (sells; buys are the mirror image). Closed bars only; the 4h state is the last 4h bar that had closed when the lower bar closed
- 4h trend: E1 = 20 EMA below 50 EMA (the user's); E2 = 8 below 13 below 21; E3 = the same EMA pair as the entry (for the 8/13/21 entry this equals E2 and is not counted twice).
- 4h context: none; LS = lower high and lower low (last two confirmed swing highs and lows, 2 bars each side, known 2 bars later, both falling); LP = LS and a pullback: one of the last 3
  closed 4h bars reached up to the trend's fast EMA (20 for E1, 8 for E2, the pair's fast one for E3), as in the picture.
- Entry on 15m / 30m / 1h: the fast EMA crosses below the slow one -> sell at the next bar's open. All 78 pairs of 5, 8, 9, 10, 13, 20, 21, 34, 50, 89, 100, 144, 200, plus the 8/13/21 stack
  (8 < 13 < 21 becoming true) = 79 entries.
- Stop (my choice, the user gave none): 0.1 ATR above the highest high of the last 10 lower bars, at least 1 and at most 5 ATR (lower timeframe) away.
- Exit: 2R target, or RIDE until the 4h trend flips. Both end after 30 days. Swaps included, stop wins ties, one trade at a time per market and setting.
Per group (FX / gold / crypto): 3 bar sizes x (E1 + E2: 79 x 2, E3: 78) = 236 trend-entry pairs x 3 contexts x 2 exits = 4,248; x 3 groups = 12,744 tries. With so many tries,
100 or more can pass the first gate by luck, so single winners mean little; the random, neighbour and money tests decide.
**Main question, one test per market group (not picked from the grid): E1 + LS + a 20/50 cross on 15m / 30m / 1h; and E2 + LS + the 8/13/21 stack.**
## Pass
2017-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread. Beats >= 90% of 20 random runs in every period (each trade moved to a random lower bar while the same 4h EMA
trend holds, same side, stop in ATR and exit). Neighbours: >= 60% of the settings with the same market, bar size, trend, context and exit are positive in all periods. Then it must add money to the
bots we have (crypto Keltner; gold trend AND gold playbook for gold; FX against Keltner + gold trend) in all three periods at the same worst drop. Built for demo only if everything passes and the
user agrees. Also reported: does each piece (structure, pullback, EMA choice, bar size) help? Tool `tools/round119.py` -> `results/round119/results.txt`.

## Result (2026-12-24, `results/round119/results.txt`, `user_setup.txt`): 0 of 12,744 pass every check, nothing built
- Checks: the fast engine equals the plain one on 4,273 of 4,273 trades (3 markets); no 4h state changes when later bars are removed; no lower bar uses an unfinished 4h bar.
- **FX: every version of the user's setup loses overall** (15m 20/50 with 4h 20/50 + LH/LL: 2R $-5.78 / -6.30 / -7.34 a trade, ride $-5.48 / -9.83 / -14.38). 9 of 4,248 FX settings positive in all periods, 0 gate passes.
  Structure and the pullback do not help FX.
- **Gold: 0 gate passes.** User's setup (15m, ride) $+16.49 / +4.38 / +17.04 a trade, $46-60 a month at $33 a trade, 12% wins, worst drop $2,104; without its best 5 trades only $276 is left
  of $6,110; beats random entries only in 2017-22. The gold playbook bot (4h 8/13/21 + 30-minute pullback) is the better version of the same idea.
- **Crypto: 243 gate passes, 5 beat random, 2 also have good neighbours, 0 add money to the Keltner bots.** User's setup (15m 20/50, 4h 20/50 + structure, ride) passes the gate: $+41.76 / +22.46 / +11.76
  a trade = $262 / $248 / $118 a month at $33 a trade, but beats random 100 / 90 / 80% (needs 90), 11% wins, 46 losses in a row, worst drop $3,865; buys $57.83 a trade, sells $1.83.
- What mattered: riding until the 4h trend flips beats a fixed 2R target on gold and crypto ($-0.67 / -5.56 / -3.50 vs $+19.19 / +4.32 / +5.09 crypto). Structure helps a little. The exact EMA pair
  matters little. Random entries in the same 4h trend already make about a quarter to a half of the crypto money: the trend is the edge, the entry adds some.
- Watch: crypto user setup on 15m, and 15m 5/9 (4h 20/50 + structure, ride) and 30m 8/50 (same pair on 4h, ride).
