# Round 120 plan (written 2026-12-24, before any result of this round): the user's 4h trend + volume profile level + candle confirmation, for trading by hand

User (with two video screenshots: a fixed range volume profile drawn from the low of a rally to its new high): "what can i trade by hand then ... can you add this confluence also ... did you put
the close above / close below or the engulfing or green candle only ... tell me the strat so i know we are on the same page". Round 119 had no candle confirmation. Volume profile was tested
before only as an indicator (rounds 21-25, failed), not as a pullback level inside a 4h trend. The video's caption is cut off; reading: the most important level is the POC (the price with the most volume).

## The rules (buys; sells are the mirror image). Closed bars only
1. Trend on 4h: T0 none / TS higher high + higher low / T20 = TS and 20 EMA above 50 EMA / T8 = TS and EMA 8 above 13 above 21.
2. Breakout: a 4h candle closes above the last confirmed swing high (2 bars each side). The leg starts at the lowest low since that swing high and runs to the highest high so far.
3. Level: fixed range volume profile from the leg's low to its high (XM 1-minute tick volume, there is no real volume on these CFDs; price steps of 1/20 of a 4h ATR). Level POC = the step with the most
   volume. Comparison level MID = the middle of the leg (50%). Both are redrawn while the leg makes new highs.
4. Pullback: price comes back down and touches the level (the first time per leg; the level must be at least 1 ATR (4h) below the leg's high). Leg cancelled if price falls below its low.
5. Candle on 15m or 1h, on the touch bar or the next 5 bars: LIMIT (no candle, order waiting at the level) / COLOR (green candle) / CLOSE (closes above the previous candle's high) / ENGULF (green
   candle whose body covers the previous red candle's body). COLOR / CLOSE / ENGULF must also close above the level; entry at the next bar's open.
6. Stop: TIGHT = 0.1 ATR (4h) below the lowest price since the touch, at least 0.5 ATR (4h) away (LIMIT: 1 ATR (4h)); LEG = 0.1 ATR below the leg's low.
7. Target: 1R / 2R / HIGH = the leg's high (skipped if under 1R away). No other exit except 30 days.
Grid per group (FX / gold / crypto): 2 bar sizes x 4 trends x 2 levels x 4 candles x 2 stops x 3 targets = 384; 1,152 tries. (LIMIT does not depend on the bar size, so 1,008 different ones.)
Part B: candle confirmation added to round 119's crosses: 4h 20/50 + structure with a 20/50 cross, and 4h 8/13/21 + structure with the 8/13/21 cross, on 15m and 1h; the candle (none / COLOR / CLOSE /
ENGULF) must appear on the cross bar or the next 5 bars; round 119 stop; 2R or ride. 2 x 2 x 4 x 2 = 32 per group, 96 tries.
## Pass
Gate: 2017-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread. Then beats >= 90% of 20 random runs per period (moved to a random bar in the same 4h trend state, same side,
stop in ATR, target in R).
By-hand test (for anything that passes, and for our ten proven bots): win rate >= 40%, at most 10 losses in a row, at most 10 trades a month, worst drop under $825 (half of $1,650) at $33 a trade.
Tool `tools/round120.py` -> `results/round120/results.txt`; the bots' by-hand table: `results/round114/byhand.py`.

## Result (2026-12-24): volume profile + candles 0 passes; three proven rules pass the by-hand test (`results/round120/results.txt`, `check.txt`, `randb.txt`, `human.txt`)
- Checks: 2,463 POC and 3,091 MID levels rebuilt from raw minutes before the touch, 0 wrong; 54,000 candle flags, 0 wrong.
- **Part A (4h trend + POC / middle pullback + candle): 0 gate passes in 929 settings with enough trades.** The user's strategy (4h structure + 20/50, POC, 2R, tight stop) on FX loses in nearly every version,
  $-6 to $-14 a trade in 2025-26; gold loses in 2017-22 and makes money later; crypto is mixed. POC beats the plain middle of the leg by $1-9 a trade on gold and $2-5 on crypto, not steadily on FX.
- **Candle confirmation changes little** (all level trades: COLOR worst or near worst, CLOSE and ENGULF within a few $ of no candle). No version turned a loser into a pass.
- **Part B (EMA cross + candle, ride): 7 crypto gate passes, 0 beat random >= 90% in all periods** (random runs use the plain cross's trade count), and all fail the by-hand test (10-26% wins, 19-46 losses in a row).
- **By hand, added after part A and B (rules already proven in earlier rounds, not new finds), no action midnight-6am Manila, $33 a trade, $ a month 2017-22 / 2023-24 / 2025-26:**
  gold 3-week breakout 55% wins, 6 losses in a row, $+14 / +20 / +36, worst drop $423; Ethereum 4h Keltner 42%, 8, $+52 / +25 / +15, $328; Bitcoin 4h Keltner 41%, 6, $+35 / +48 / +9, $214.
  All three: 4.7 trades a month, 46% wins, $+101 / +93 / +60, worst drop $565, worst month $-191, best $+1,272, 55% of months up. All 12 neighbours positive in all periods.
  The rebuilt gold rule has 83% of the bot's entries (98% / 95% on crypto). A 0.01-lot gold trade now risks about $53-56, more than $33.
