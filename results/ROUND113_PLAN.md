# Round 113 plan (written 2026-12-20, before any result of this round): a bot that adapts to the market's condition

User: "analzye the market itself so it can trade exactly the status, meaning it should adapt".
Tested before and failed: re-picking the best recent rule per market each quarter (ADAPTIVE), trend / chop switch by variance ratio (round 8), an open-type day
trader (MARKET_READER), machine learning on price facts (ML_WALKFORWARD, rounds 29-31), switching bots by their results (84-87). New here: an explicit market
condition decides the TYPE of trade, and the condition -> trade table is re-learned every month from the past only.

## Condition, read at every bar close (1h or 4h)
Trend = round 112's 10 votes: up (>= 80% agree), down, mixed. Activity = ATR14 / price vs its last year: quiet, normal, busy (thirds). 9 conditions; a second
version adds the daily trend (27).
## Six trade types (entry at the next open, minute-path stops, swaps, today's XM costs)
RIDE buy / sell: the votes agree; out when they are even; stop 3 ATR. BREAK buy / sell: close beyond the last 20 bars; out across EMA20; 3 ATR.
FADE buy / sell: close more than 1.5 ATR from EMA20, trade back to EMA20; stop 2 ATR.
## Learning
On the 1st of each month, per group (FX / gold / crypto), each condition x trade type is switched on if its trades CLOSED so far (last 2 years, or all since 2017) number
>= 20, average > 0 and have t >= 1 (or 2). One position per market, first signal wins. First traded month January 2019.
2 bar sizes x 2 condition sets x 2 memories x 2 t levels x 3 groups = 48 tries.
TEXTBOOK (no learning): up -> RIDE buy, down -> RIDE sell, mixed + quiet / normal -> FADE both ways, mixed + busy -> stay out. 2 x 3 = 6 tries. Total 54.
## Pass
2019-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread. Must also beat the same learner that does NOT see the condition (else
adapting adds nothing) in all three periods, and >= 90% of 200 runs with the conditions shuffled between trades of the same type. Then: does it add money to the bots we have
(crypto Keltner / gold trend) in all three periods at the same worst drop? Built only if it passes; replacement only if it makes more at the same drop.
About 1 of 54 reaches t >= 2 by luck. Tool: `tools/round113.py` -> `results/round113/results.txt`.

## Result (2026-12-20, `results/round113/results.txt`): FAILED, the adaptive bot is not built
- **54 tries, 1 passes the first gate** (about 1 expected by luck): crypto 4h, 27 conditions, memory since 2017, t >= 1: $7.81 / $6.51 / $1.35 a $33 trade (2019-22 /
  2023-24 / 2025-26). It beats the blind learner in all periods but shuffled conditions only 97% / **78%** (needed 90%) -> fail.
- **Money vs the Keltner bots** at the same worst drop: $2.8 / $7.1 / $2.0 a week alone vs $11.1 / $17.8 / $4.4; added on top it lowers them to $6.3 / $11.7 / $3.0.
- **Why:** in hindsight only one kind of trade paid clearly and broadly: buying strength while crypto goes up (gold too, from its rally). Selling falls and fading quiet ranges lost
  or broke even in most conditions (fading quiet FX -$0.2 to -$5.7 a trade), so there is little worth switching to, and switching late costs money.
- FX: 0 settings positive in all periods; the learner mostly switched itself off. TEXTBOOK (no learning) loses on FX (-$2.81 / -$2.47 / -$2.92 on 1h).
- Watch only: crypto 4h, 27 conditions, t >= 2: $9.61 / $14.88 / $6.34 a trade, better than the blind learner in all periods, but t 1.6 in 2019-22.
