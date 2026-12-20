# Round 68 plan (written 2026-12-01, before any result): the "night scalper" on the FX majors

A famous MT4 expert-advisor family ("night scalpers") trades the quiet hours after the New York close: when price
stretches outside a Bollinger band in the calm evening session it usually drifts back to the middle, so they fade it
with a small target and a wide stop (high win rate). Scalping on 1-5 minute bars and Bollinger fades in general failed
before, but never restricted to the quiet evening window where this family claims its edge. Own design, no questions.
FX majors (EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD), XM minute data, 15-minute New-York-clock bars,
today's XM costs and swaps (positions can cross the 17:00 rollover only if held into the next evening, which the time
exit prevents).

## Rule
Window: signal bars closing from 18:15 to 23:00 New York time, Monday-Thursday evenings (Friday evening skipped: thin
market before the weekend). Bollinger(20, k) on 15-minute closes, ATR14 on 15-minute bars.
- Close below the lower band -> buy at the next minute's open; close above the upper band -> sell.
- Target: the middle band at the signal; stop: 2 x ATR14 beyond the entry; time exit at 01:00 New York.
- One position per pair at a time. 1R = the stop; $ = R x $33.

## Candidates (2): k = 2.0 and k = 2.5, all 7 majors pooled.
## Pass (each candidate) - as round 52 for FX
1. BUILD 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, more than half of the pairs
   positive, beats >= 95% of 200 random-timing draws (same side, same stop / target as shares of price, same time limit,
   random day within +-60 days at the same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round68.py` -> `results/round68/results.txt`.

## Result (2026-12-01, `results/round68/results.txt`): 0 of 2 pass - loses heavily on every pair
| Candidate | 2017-22 | 2023-24 | 2025-26 | pairs up |
|---|---|---|---|---|
| Bollinger 2.0 | 13,686 trades, win 44%, -0.19R, t -14.17 | -0.24R | -0.25R | 0 / 7 |
| Bollinger 2.5 | 7,173 trades, win 42%, -0.19R, t -10.18 | -0.22R | -0.23R | 0 / 7 |
- In plain words: the evening fade does pull back more often than random entries would (beats random copies), but XM's
  night-time spread is wide compared with the small 15-minute moves, so every pair loses in every year. Night scalpers
  need a raw-spread / ECN account; on this account they are a sure loser.
Status: FAILED (0 of 2). Live bots NOT changed.
