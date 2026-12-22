# Round 115 plan (written 2026-12-21, before any result of this round): fair value gaps (FVG), led by the market analysis

User: "can you tell me if theirs a way tho? What about the fvg?" (after round 113's adaptive bot failed).
Tested before and failed: plain FVG retests, FVG with 6 factors, higher-timeframe FVG false breakouts (round 23), NY-open sweep + FVG and inverse FVG
(rounds 22 / 24), Fibonacci + FVG (21), gold AMD with an FVG limit entry (94: best about break-even). Those were mostly 5-minute to 1-hour trades with fixed
targets. New here: 1h / 4h / daily gaps, taken only in the direction the market analysis says (round 112's 10 votes, or the 200 EMA), with a trend exit as well as fixed targets.

## The rules (no look-ahead: a gap is known when its third bar closes)
Bullish gap at bar k: low[k] > high[k-2] (bearish: high[k] < low[k-2]). Size = gap / ATR14; filter none or >= 0.5 ATR.
Entry: limit order at the gap's near edge (top of a bullish gap) or its middle, live for the next 10 bars; long fills when the ask reaches the level (at the open if it opens through).
Stop: S1 beyond the first bar of the three (low[k-2] for a buy), at least 0.3 ATR away; S2 3 ATR from the fill.
Exit: 2R target, or the trend exit (a bar closes back across EMA20; out at the next open). Stop always on. One trade at a time per market and setting.
Direction filter: T0 none (both sides), T1 analysis = 10-vote score >= +0.8 for buys / <= -0.8 for sells at bar k, T2 close vs EMA200.
Grid: 3 bar sizes x 3 filters x 2 sizes x 2 entries x 2 stops x 2 exits = 144 per group (FX / gold / crypto) = 432 tries. About 4 reach t >= 2 by luck.
## Pass
2017-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread.
Then the gap must matter: (A) beat buying at market on the bar after the gap (same stop rule and exit) in all three periods, and (B) beat >= 90% of 20 runs where each trade
is moved to a random bar with the same filter direction (same side, stop distance in ATR and exit rule). Then the money test: does it add money to the bots we have (crypto Keltner,
gold trend; FX against both) in all three periods at the same worst drop? Built for demo only if everything passes.
Tool: `tools/round115.py` -> `results/round115/results.txt`.

## Added after the first run, before these numbers (2026-12-21): stricter checks on the 16 that passed A and B
The random control (B) bought at market, but the FVG trades use limit orders. So, for each of the 16:
- C Random limit orders: each trade moved to a random bar with the same filter side; a limit order the same distance below / above that bar's close (in ATR), live 10 bars,
  same stop distance in ATR and exit. 20 runs; the FVG must beat >= 90% in every period. This asks whether the GAP matters or just buying a dip with a limit order.
- D Fill realism: a limit only fills when price trades THROUGH it by 0.02 ATR and by 0.05 ATR (not on a touch); still > 0 in all periods?
- E Buys vs sells separately, years up, and neighbours (live 5 / 20 bars, minimum stop 0.2 / 0.5 ATR, target 1.5R / 3R where the exit is 2R).
Survives only if C, D (0.05 ATR) and most of E hold. Tool: `tools/round115b.py` -> `results/round115/robust.txt`.
- F Bot-style fill (added before its numbers): our bots cannot leave limit orders, so the 1-minute bot would see the bid touch the level, then buy / sell at market at the next
  minute's open (like the US100 breakout bot). Run for the six that add money; must stay > 0 in all periods. `tools/round115c.py` -> `results/round115/botfill.txt`.

## Correction (2026-12-21, found before building): the first runs took gaps in the order they FORMED
An older gap that filled later could block a newer gap that filled earlier, which uses future information (round 23 found the same bug). All three tools now trade
every gap on its own, then take trades in the order they FILL, one at a time. Everything above is rerun with that fix; the numbers above it are void.

## Result after the correction (2026-12-21, `results/round115/results.txt`): FAILED, nothing built
- **432 tries, 4 pass the first gate (about 4 expected by luck), all crypto 4h, and all 4 lose to random entries in 2023-26** (beat random 0-45%). 0 reach the money test.
- FX 0 of 144 settings positive in all periods; gold 26 of 144; crypto 10 of 144. Gold 4h, all settings together: $0.54 / $2.76 / $2.85 a trade; best worst-period gold setting
  (daily, analysis filter, gap >= 0.5 ATR, middle, 2R) $4.52 / $13.52 / $10.94 a trade on only 38 / 8 / 14 trades (t 0.6-0.8): watch only.
- Waiting in the gap with a limit order still beats buying at market after the gap (all trades: gold 4h $2.76 vs -$6.02 in 2023-24), but mostly because a market entry
  next to a small stop pays a lot of spread; it does not make the gap a winner.
- **The first run's gold "winners" (47 gate passes, 10 of 10 years up, survived bot-style fills) came only from the fill-order bug**: choosing gaps in the order they formed let
  an older gap that filled later block newer gaps' losing trades. Kept in `results/round115/void/` as a warning. Same lesson as round 23.
