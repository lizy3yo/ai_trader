# Round 57 plan (written 2026-12-01, before any result): the second leg at day-trading speed on gold and crypto shorts

Round 52 tested the second leg outside crypto longs on 2- and 4-hour bars: gold long was a small plus (t 0.86) and crypto
short a weak plus (t 0.95); FX lost. Round 53 found the crypto long version gets MORE trades and keeps its edge on
30-minute and 1-hour bars. Do gold longs and crypto shorts become provable with the extra trades of faster bars? FX is
left out (it lost on both sides and its spread is worse relative to its moves). Own design, no questions.
XM minute data, New-York-clock bars, today's XM costs and swaps.

## Rule: as round 52 (Keltner EMA24 +- 2 ATR base, join at +2 ATR, own 3-ATR stop, exit with the base); shorts mirror.
## Candidates (4): GOLD long 30-minute, GOLD long 1-hour, CRYPTO short 30-minute, CRYPTO short 1-hour (BTC + ETH pooled).

## Pass (each candidate) - as round 52
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, more than half of the markets
   positive (crypto: both), beats >= 95% of 200 random-timing draws.
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round57.py` -> `results/round57/results.txt`.

## Result (2026-12-01, `results/round57/results.txt`): 0 of 4 pass
| Candidate | 2017-22 | 2023-24 | 2025-26 | Beats random |
|---|---|---|---|---|
| Gold long 30-minute | 326 trades, +0.07R, $11/mo, t 1.06 | -0.01R, $-2/mo | +0.38R, $59/mo (t 2.63) | 94% |
| Gold long 1-hour | 179, +0.10R, $8/mo, t 0.82 | +0.28R, $25/mo | +0.27R, $23/mo (t 2.74) | 84% |
| Crypto short 30-minute | 660, +0.05R, $16/mo, t 0.79 | -0.13R, $-50/mo | 0.00R | 98% |
| Crypto short 1-hour | 345, +0.06R, $10/mo, t 0.69 | +0.14R, $24/mo | +0.05R, $10/mo | 92% |
- In plain words: on gold the idea only paid in the 2023-26 gold rally (2017-22 barely positive, t 1.06 / 0.82 - needs 2.0);
  crypto shorts are noise. Faster bars did not rescue either. The second leg remains a crypto-up-move edge only.
Status: FAILED (0 of 4). Gold long 1-hour noted as watch (strong 2023-26, weak 2017-22). Live bots NOT changed.
