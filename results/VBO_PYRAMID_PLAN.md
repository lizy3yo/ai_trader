# Breakout Pro 4: pyramiding - add to the winners on trend days (written 2026-11-29, before any result)

User: "why so small ... tailor something that makes it work". The breakout makes ~$1 a trade at $10 risk because a normal
win is ~1x the risk; the money is in a few trend days (`VBO_EXITS_PLAN.md`: every early exit loses money). Professional
trend traders put more size on exactly those days by ADDING to a winner, with the first position's stop moved to
breakeven, so the worst case stays about the first risk ($10). Never tested here (exits, filters, sessions, re-entries were).

## Rule (US100, US500; the bot-fill breakout of `tools/vbo_exits.py`, flat 15:55)
First unit: as today (risk = distance to the open stop = 1R = $10). Adds are the same size as the first unit,
filled by a stop order (longs buy the ask; a bar opening past the level fills at its open).
- P1: one add at +1R; then the stop for everything moves to the first entry price.
- P2: adds at +1R and +2R; after the 1st add the stop -> first entry, after the 2nd add the stop -> the 1st add's price.
- P3: one add at +0.5R; stop for everything -> first entry - 0.5R x 0.5 (so the worst case stays ~1R).
If an add and the new stop fall in the same minute, the stop is assumed hit at the new level.

## Pass (all needed, fixed now)
On BOTH indices, in BUILD 2017-22, CHECK 2023-24 and EXAM 2025-26: average $ a trade above BASE AND risk-adjusted
return (avg/sd x sqrt(trades a year)) at least BASE x 0.9; worst drop (fixed $10 first risk, 2017-26) no more than 1.25 x
BASE's; biggest single-trade loss no more than $15; still above BASE on average with double spread.
3 variants x 2 indices. A pass is shown as dollars a month, best / worst month and worst drop.
Tool: `tools/vbo_pyramid.py` -> `results/daytrade/vbo_pyramid.txt`.

## Result (2026-11-29, `results/daytrade/vbo_pyramid.txt`): FAILED, 0 of 3
Adding to winners raises the dollars but the risk grows faster, so it is the same as simply risking more:
- US100: BASE $18 a month (worst drop -$152) -> P1 $23 (-$234), P2 $25 (-$256), P3 $27 (-$281); risk-adjusted return
  falls in 2023-26 (EXAM Sharpe 1.13 -> 0.58-0.82).
- US500: BASE $12 a month (-$269) -> $15-21 a month with drops -$299 to -$443; with double spread it loses money.
The worst single trade stays ~$10-13 (the breakeven stop works), but giving back the open profit on the added units makes
longer, deeper losing runs. Keep one unit; to earn more, the honest levers are account size or the risk percentage.
