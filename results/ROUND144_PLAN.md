# Round 144 plan (written 2026-12-25, before any result of this round): a trailing stop on the gold 15m 20/50 rule

User: "now how about a trailing stop loss? will that work". Entries unchanged (the confirmed rule, 225 signals), same first stop (1 ATR past the entry candle), same 4h exit and 30 days, one trade at a time with each version's own exits. Only the stop afterwards changes.
**BASE** = fixed stop, target 5R (R = the first stop's distance, $750). **HOLD** = fixed stop, no target.
**Break-even:** stop to the entry price once price has been 1, 2 or 3R in profit.
**Trails (10):** R1 / R2 / R3 = 1, 2, 3R behind the best price; A3 / A5 = 3 or 5 ATR (15m, at entry) behind the best price; L1 / L3 / L10 = the lowest low (highest high) of the last 1, 3 or 10 closed candles; E20 / E50 = out when a 15m candle closes past the 20 or the 50 EMA. A stop only moves in the trade's favour. Bar levels move only when a candle has closed; R and ATR trails follow from the next minute.
Each trail starts at once, after +1R, or after +2R. Each with the 5R target and without a target: 2 + 6 + 60 = 68 versions.
March 2015 to November 2026, minute data, today's XM costs. Periods 2015-16 / 2017-22 / 2023-24 / 2025-26. The same on 10m, 20m, 30m as a check.
**A version may replace BASE only if** it makes at least as much money, at least as much per $ of worst drop, money in all four periods, its two neighbours in the start setting are also at least as good per $ of drop as BASE, and it is better than BASE on the 10m, 20m and 30m charts added together. 68 versions on 182 trades: the best one will look good by luck, so a single good number is not enough.
Tool `tools/round144.py`.

## Result (2026-12-25; `15m.txt`, `read.txt`)
**0 of 66 changed stops beat the fixed stop and 5R target, neither in money nor per $ of drop. Rule unchanged.** Second slow calculation of 177 trades: identical.
| $750 a trade | Trades | Wins | Total | A month (15-16 / 17-22 / 23-24 / 25-26) | Drop |
|---|---|---|---|---|---|
| BASE | 182 | 30% | $103,537 | 734 (1,172 / 690 / 497 / 701) | $7,241 |
| Break-even from +3R | 183 | 29% | $94,126 | 668 | $7,241 |
| E50 from +2R, no target (most money of the trails) | 184 | 36% | $89,794 | 637 | $13,348 |
| **R3, 5R target (best per $ of drop of the trails)** | 183 | 35% | $86,203 | 611 (1,166 / 507 / 640 / 378), no losing year | $7,241 |
| Break-even from +1R | 190 | 17% | $42,992 | 305 | $11,889 |
| R1 from +1R, no target | 197 | **51%** | $35,741 | 253 | $15,561 |
| L1 (last candle) at once | 222 | 27% | -$12,345 | -88 | $17,459 |
| HOLD, no target, no trail | 154 | 9% | $596 | 4 | $44,219 |
Why: 62 of the 225 signals reach the full 5R. R1 from +1R cuts 59 of them short ($1,281 instead of $3,713), R3 cuts 13. Losers get smaller ($236 / $577 instead of $750) but that does not pay for it.
Other charts (all weak or losing anyway): R3 is worse on 10m, better on 20m and 30m. Nothing passes on 15m, so no candidate. Next is round 145.

## Follow-up: the user's ladder (planned 2026-12-25 before its result)
User: "when reach 1:1 move to breakeven and when 1:2 move to 1:1 or when 1:3 move to 1:1". Same trades, 5R target, stop moves in steps when price has touched the level (from the next minute):
A = 1:1 -> entry, 1:2 -> 1:1. B = 1:1 -> entry, 1:3 -> 1:1. Around them: C = full ladder, always one step behind (1:1 -> entry, 1:2 -> 1:1, 1:3 -> 1:2, 1:4 -> 1:3); D = only 1:2 -> 1:1; E = only 1:3 -> 1:1; F = 1:2 -> entry, 1:3 -> 1:1; G = 1:3 -> 1:1, 1:4 -> 1:2. Also A, B, C without a target. Same pass rule as above. Tool `results/round144/ladder.py`.
Result (`ladder.txt`, `ladder_other.txt`; a sixth of the trades checked minute by minute, identical): **0 of 10 ladders beat the fixed stop.** At $750 with the 5R target: A 191 trades, 34% wins, $42,816 ($304 a month), drop $11,290, 3 losing years, 38 of the 62 full winners cut short. B 23%, $32,931, drop $15,113. C 33%, $40,032. D 45%, $75,210, drop $10,066. **E (only 1:3 -> 1:1) 38%, $83,447 ($592), drop $8,405, best of them.** F $70,556, G $84,377 with drop $10,567. The step to the entry price at 1:1 does the damage: it stops 29 of the 62 full winners at about zero.

## Follow-up 2: every step between 1:1 and 1:5 (planned 2026-12-25 before its result)
User: "check between 1:1 to 1:5 tho". **Whole steps, complete:** at 1:1, 1:2, 1:3 and 1:4 the stop may stay, or move to the entry or any whole level below the one reached, never back; targets 1:1, 1:2, 1:3, 1:4, 1:5 = 1 + 2 + 5 + 14 + 42 = 64 versions. **Half steps, one move only,** target 1:5: move at 1, 1.5 ... 4.5 to 0, 0.5 ... half a step below = 44 more. Same trades, costs, periods and pass rule. The best of 108 is flattered by luck, so it has to pass every point of the rule. Tool `results/round144/grid.py`.
Result (`grid_*.txt`, `gridread.txt`; 98 versions, the plan's 108 counted ten half-step ones twice): **the earlier the stop moves, the less it makes.** Best single move at each level, target 1:5: 1:1 -> $42,992; 1:1.5 -> $70,391; 1:2 -> $81,350; 1:2.5 -> $89,644; 1:3 -> $94,126; 1:3.5 -> $94,206; 1:4 -> $104,155; 1:4.5 -> $107,986; never $103,537. No whole-step version beats never moving it. Targets with a fixed stop: 1:1 54% wins $7,999; 1:2 43% $38,517; 1:3 37% $63,237; 1:4 33% $83,146; 1:5 30% $103,537.
**1:4.5 -> 1:1.5 meets every point of the written rule** (money, $10.6 against $10.1 per $100 of drop, four periods, 10m/20m/30m together $41,311 against $34,540, neighbour 1:4 -> 1:1.5 $10.2; it has only one neighbour, since 1:5 is the target). But it is +$4,450 in 11.7 years from 7 changed signals of 225 (5 better, 2 worse), 19% chance of no gain by resampling before counting that it is the best of 98. **Read as a tie: rule not changed.**
