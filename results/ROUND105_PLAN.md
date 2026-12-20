# Round 105 plan (written 2026-12-10, before any result of this round): trend-indicator zoo - hunt for a new winner

User: "test it find a winner strat". After round 104 the lesson is: the few things that pass are slow trend followers
with wide stops (crypto Keltner 4h, gold Donchian 1h). So this round tests 12 trend-indicator families that have
NOT been tested in rounds 1-104 (or only inside YouTube batches), each as a plain trend follower with a wide stop.
A winner must also ADD money to the bots we already run (crypto: the Keltner bots; gold: the gold bot's Donchian rule).

## Families (2 settings each; entry = the bar the bullish condition starts, next bar's open; mirror for shorts)
| Code | Entry long | Exit long | Settings |
|---|---|---|---|
| AROON | Aroon up > down and up >= 70 | down > up | n 25 / 50 |
| VORTEX | VI+ crosses above VI- | VI- > VI+ | n 14 / 28 |
| LINREG | slope of the n-bar linear regression of closes turns > 0 | slope < 0 | n 50 / 100 |
| KAMA | close above Kaufman adaptive MA and KAMA rising | close < KAMA | ER 10 / 30 (fast 2, slow 30) |
| SUPERT | Supertrend flips up | flips down | ATR 10 x 3 / 20 x 4 |
| HULL | Hull MA turns up | turns down | n 55 / 100 |
| ICHI | close above the cloud and above kijun, tenkan > kijun | close < kijun | 9/26/52 and 20/60/120 |
| PSAR | Parabolic SAR flips long | flips short | 0.02/0.2 and 0.01/0.1 |
| HEIKIN | k Heikin-Ashi up candles in a row with no lower wick | a Heikin-Ashi down candle | k 2 / 3 |
| TRIX | TRIX crosses above 0 | TRIX < 0 | n 15 / 30 |
| TSMOM | close > close n bars ago | close < close n bars ago | n 100 / 300 |
| CCI | CCI crosses above +100 | CCI < 0 | n 20 / 50 |

- Bars 1h / 4h / daily (4h and D from 17:00 New York). Sides: long only, short only (tested separately).
- Exits: X1 the family's own exit + a fixed 3-ATR(14) stop; X2 the same + a close-based chandelier (out at the next
  open after a close more than 3 ATR(entry) below the highest close since entry).
- One position at a time per market and try.
Tries: 12 families x 2 settings x 3 bar sizes x 2 sides x 2 exits = 288 per group (FX / GOLD / CRYPTO), 864 in all.

## Gate (same as rounds 99-104)
Today's XM spread + 1.5 x check; swaps; minute-path stops. $ = R x $33 a trade (x 0.30 for the $500 x 2% account).
BUILD 2017-22: n >= 100, avg > 0, t >= 2; CHECK 2023-24 > 0; EXAM 2025-26 > 0; > 0 at 1.5 x spread in all three;
beats random entries (same side, stop, hold, +-60 days) >= 90% in BUILD and in CHECK+EXAM.
Then "adds money": combined with the existing bot on that market, scaled to the existing bot's own worst drop, it must
make more $ a week than the bot alone in all three periods (crypto vs the BTC/ETH Keltner rule; gold vs the gold bot
rule: 1h close above the prior 360-bar high, above EMA400, 3-ATR stop, 5-ATR target). FX has no bot: a FX pass only
needs the gate + random control.
Also reported: $ a trade by family, by bar size, by side. Live bots and the dashboard are NOT touched.
Tool: `tools/round105.py` -> `results/round105/results.txt`.

## Result (2026-12-10, `results/round105/results.txt`): 0 new winners
- 1.86 million trades. FX: 0 of 288 positive in all three periods; every family loses $2-4 a trade, long and short.
- GOLD: 103 of 288 positive in all three periods (longs; shorts lose), but **0 pass the gate**: 2017-22 is too weak
  (best t 1.81, 1h LINREG 50 long + chandelier, $5.09 / $5.67 / $11.47 a trade). This is mostly gold's 2023-26 rally;
  the gold bot's Donchian rule already holds that edge.
- CRYPTO: 33 gate passes, 28 beat random (all LONG, nearly all 4h: Aroon, CCI, Heikin-Ashi, Hull, Ichimoku, linear
  regression, Supertrend, TRIX, TSMOM, Vortex). So the crypto trend edge is real whatever indicator you use, but
  **none adds money on top of the Keltner bots**: together, at Keltner's own worst drop, every one makes less in
  2017-22 ($3.9-11.9 vs $14.0 a week). Best: 4h linear regression 50 long + chandelier, $7.4 / $14.9 / $9.0 vs $14.0 /
  $17.8 / $4.4 (helps only 2025-26). They are the same trades as Keltner, so they add risk, not money.
Status: FAILED as new streams. Confirms the pattern: crypto 4h trend longs work (we already run them); gold longs
follow the gold rally (already run); FX trend loses at XM costs. `results/round105/trades.pkl` not for git.
