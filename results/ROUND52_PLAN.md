# Round 52 plan (written 2026-12-01, before any result): the "second leg" on gold, FX majors and crypto shorts

Rounds 26 and 51 passed the crypto second leg (long): after a Keltner breakout, join only once that trade is already
2 ATR in profit. Round 37 showed the plain Keltner breakout fails on gold and FX, but the second leg filters out most
false breakouts (it only trades moves that already ran). Does joining a move that is already under way work outside
crypto longs? Own design, no questions. XM minute data, New-York-clock bars, today's XM costs and swaps.

## Rule (both sides; short = mirror)
Base signal: bar close crosses above EMA24 + 2 x ATR24 (short: below EMA24 - 2 x ATR24); base entry at the next bar's
first minute; base trade ends at the next open after a close back below (short: above) EMA24, or at its 3-ATR stop.
Second leg: the first bar close >= base entry + 2 x ATR(at the signal) (short: <= base entry - 2 ATR) while the base
trade is still open -> enter at the next bar's first minute; stop 3 x ATR(at that bar) away; exit with the base trade
(or the own stop). 1R = the second leg's stop; $ = R x $33. Longs buy the ask, shorts sell the bid.

## Candidates (10): 2-hour and 4-hour bars for each group
GOLD long, GOLD short, FX long (7 majors pooled), FX short (7 majors pooled), CRYPTO short (BTC + ETH pooled).

## Pass (each candidate) - as rounds 37 / 51
1. BUILD 2017-22: >= 50 trades (FX: >= 100), average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, more than half of
   the markets positive, beats >= 95% of 200 random-timing draws (same side, same stop as a share of price, held as
   long, random day within +-60 days).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round52.py` -> `results/round52/results.txt`.

## Result (2026-12-01, `results/round52/results.txt`): 0 of 10 pass - the second leg only works on crypto longs
| Group | 2017-22 (2-hour) | 2023-24 | 2025-26 | Beats random |
|---|---|---|---|---|
| Gold long 2h | 94 trades, +0.16R, $7/mo, t 0.86 | +0.11R, $6/mo | +0.05R, $3/mo | 93% |
| Gold long 4h | 56, +0.10R, $3/mo, t 0.46 | +0.10R, $3/mo | +0.33R, $11/mo | 59% |
| Gold short 2h / 4h | -0.02R / -0.15R | ~0 | +0.15R / -0.18R | 57% / 10% |
| FX long 2h / 4h (7 majors) | -0.07R ($-21/mo) / -0.05R | -0.14R / 0.00R | -0.01R / 0.00R | 4% / 0% |
| FX short 2h / 4h | -0.03R / -0.01R | -0.15R ($-42/mo) / -0.15R | -0.19R ($-55/mo) / -0.12R | 34% / 60% |
| Crypto short 2h | 172, +0.24R, $19/mo, t 0.95 | +0.14R, $11/mo | +0.10R, $11/mo | 98% |
| Crypto short 4h | 91, +0.23R, $10/mo, t 0.82 | -0.18R | +0.39R, $20/mo | 82% |
- In plain words: joining a move that is already under way only pays on crypto going UP. On gold it is a small,
  unproven plus (it just follows gold's rally); on the forex majors it loses either way; crypto shorts are positive in
  all three periods on 2-hour bars but far too weak to trust (t 0.95, needs 2.0).
Status: FAILED (0 of 10). Crypto short 2h noted as watch-only. Live bots NOT changed.
