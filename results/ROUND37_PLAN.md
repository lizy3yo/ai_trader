# Round 37 plan (written 2026-12-01, before any result): the live bots' rules on the other markets, one side at a time

The two rules that work live are the crypto Keltner breakout (4-hour) and the gold 360-hour Donchian breakout (1-hour).
Round 32 ran both on all 10 markets in both directions mixed together; here each side and each market group is judged on
its own, with round 28's gates. Trades = round 32's simulations (`results/round32/<tag>/sys_<SYM>.pkl`; today's XM costs,
1.5 x spread run), no new rules. Own design, no questions.

## Candidates (8; the live pairs and earlier-tested shorts are left out)
- KELTNER-4H LONG on GOLD; KELTNER-4H LONG on FX (7 majors pooled); KELTNER-4H SHORT on FX; KELTNER-4H SHORT on GOLD.
- DONCHIAN-1H LONG on CRYPTO (BTC + ETH); DONCHIAN-1H LONG on FX; DONCHIAN-1H SHORT on FX; DONCHIAN-1H SHORT on CRYPTO.
Rules as round 32 (Keltner: EMA24 +- 2 ATR breakout, exit after a close back through the middle, 3-ATR stop;
Donchian: first close beyond the prior 360 hourly bars with EMA400 on the same side, stop 3 ATR(14), target 5 ATR(14)).
1R = the 3-ATR stop; $ = R x $33.

## Pass (each candidate)
1. BUILD 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, more than half of the group's
   markets positive, beats >= 95% of 200 random-timing draws (each trade copied 20 times on a random day within +-60 days
   at the same clock time, same side, same stop and target as a share of price, held as long; Donchian: same bracket).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Lot-size check for any pass. Tool: `tools/round37.py` -> `results/round37/results.txt`.

## Result (2026-12-01, `results/round37/results.txt`): 0 of 8 pass
- DONCHIAN-1H LONG on CRYPTO (the gold bot's rule on BTC + ETH) passes step 1: 2017-22 349 trades, +0.34R, $54/month,
  t 3.35, beats random 98% - then fades: 2023-24 +0.09R (t 0.49), 2025-26 +0.04R ($5/month) -> fail.
- KELTNER-4H LONG on GOLD: +0.11 / +0.21 / +0.49R ($6 / $13 / $27 a month) but 2017-22 t 0.82, beats random 66% -> fail.
- Every FX version loses in 2017-22 and 2023-24 (-0.05 to -0.15R); only USDJPY longs are positive in all three periods
  (Donchian +0.16 / +0.10 / +0.13R, ~$10/month) - one market of 14 tries, not a pass.
- Crypto Donchian shorts +0.22R in 2017-22, -0.18R in 2023-24.
Status: FAILED. No bot written, live bots NOT changed.
