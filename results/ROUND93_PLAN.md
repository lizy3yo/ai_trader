# Round 93 plan (written 2026-12-04, before any result of this round): AMD - accumulation, manipulation, distribution

The user: "how about the strategy of accumulation manipulation distribution". AMD (ICT's "Power of 3"): price builds a
quiet range (accumulation, usually the Asian session), then fakes out one side to grab stops (manipulation, usually
London), then runs the other way for the rest of the day (distribution, London / New York). Earlier tests touched it
only in other forms: round 22 "NY-open AMD + inverse FVG" video on 5-minute bars, 2023-26 only (-0.31R, failed);
round 28 Asian-range stop-hunt reversal with 1:10 / 1:20 / 1:30 targets only (failed). This round tests the classic
session AMD and the daily Power of 3 with their normal exits, on the full 2017-26 data. Own design, no questions.

## Markets, periods, costs
GOLD, 7 FX majors, BTCUSD, ETHUSD (XM minute data, New York clock; a trading day runs 17:00 -> 17:00 New York).
BUILD 2017-22, CHECK 2023-24, EXAM 2025-26. Today's XM spreads (round 27 "today"), also 1.5 x spread and no costs.
Longs fill at the ask, exit at the bid (shorts the mirror). Swaps on rollovers. Daily ATR(14) and SMA(20) from
trading-day bars, known before the day starts. One trade a market a day at most.

## Entries
- S1 Asian sweep: Asian range = 19:00-23:59 New York. From 01:00 to 04:59 New York (London open), price trades
  beyond one side of the range, then a 5-minute bar closes back inside -> trade the other way at the next minute.
  If both sides were taken before a close back inside -> no trade that day.
  Stop: beyond the sweep extreme by 0.05 daily ATR (at least 0.1 daily ATR from entry).
- S2 = S1 only when the Asian range is tighter than its own median of the 60 days before (a "real" accumulation).
- S3 = S1 only in the trend's direction: buy a low sweep only when yesterday closed above SMA(20); sell a high sweep
  only below it.
- P1 Power of 3, limit: midnight open (00:00 New York). Uptrend (yesterday above SMA 20): buy limit at the midnight
  open - 0.2 daily ATR, live 00:00-07:59 New York; downtrend: sell limit at open + 0.2 ATR. Stop 0.5 daily ATR.
- P2 Power of 3, reclaim: trend as P1; after price trades 0.2 daily ATR below the midnight open (00:00-07:59), the
  first 5-minute close back above the open -> buy (mirror for sells). Stop: the low since midnight - 0.05 ATR (at
  least 0.1 ATR).
- P3 = P2 with no trend filter (whichever side fakes first).
## Exits (each entry with each exit)
- X1 natural target: S -> the other side of the Asian range; P -> yesterday's high (buys) / low (sells) if beyond
  the entry; out at 16:00 New York if not hit.
- X2 target 2 x the stop; out at 16:00 New York.
- X3 no target, out at 12:00 New York (end of the New York morning).
- X4 no target, out at 16:00 New York.
Stop and target in the same minute -> the stop.

## Works if (per market and per group GOLD / FX / CRYPTO; 6 entries x 4 exits; chosen on BUILD only)
BUILD average R > 0 with t >= 2 and >= 300 trades; CHECK > 0; EXAM > 0; 1.5 x spread > 0 in all three; then beats
random timing (same side, same stop and target in daily ATR, same clock time and holding time, random day +-60 days,
200 draws) in >= 90% in BUILD and in CHECK + EXAM. Verdict "works (backtest)" only if all hold.
## Reported
A. Each entry x exit, all 10 markets together and per group: trades a year, win rate, average R with costs / no costs,
   $ a trade and $ a trading day at $33 a trade ($1,650 at 2%).
B. Per group: average R in BUILD / CHECK / EXAM, no-cost BUILD, 1.5 x spread BUILD.
C. How often the "manipulation" really reverses: after an S1 sweep, the share of days that reach the other side of
   the Asian range before 16:00, vs the share that keep going the sweep's way by 1 Asian range.
D. Gate.

Tool: `tools/round93.py` -> `results/round93/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-04, `results/round93/results.txt`): AMD / Power of 3 does not work; the "fake-out" is more often a real breakout
- Gate: 288 tries (10 markets + 3 groups x 6 entries x 4 exits), **0 pass BUILD** (best: BTCUSD P2 out 16:00 +0.085R on
  183 trades, t 0.5; under 300 trades and not significant). The random-timing check (E) had nothing to test.
- Does the manipulation reverse? (section C, 23,000 London sweeps of the Asian range): price ran 1 more Asian range
  the sweep's way first on 46% of days and came back to the other side first on only 39% (rest: neither by 16:00).
  Same in BUILD and in CHECK + EXAM; no market where reversals clearly win (USDCAD / USDCHF / EURUSD ~ even; gold 40% vs
  49%; crypto 31% vs 43%). The AMD story has it backwards more often than not.
- In dollars at $33 a trade, 2017-26, all 10 markets: Asian sweep + close back inside (S1, target the other side)
  wins 28%, -$8.49 a trade, ~8 trades a weekday -> -$66 a day; tight-Asia or trend-filtered versions the same per
  trade (-$8.2 to -$8.4). Power of 3 limit (P1) wins 48% but -$2.83 a trade (-$14 a day); reclaim (P2 / P3) -$3 to -$4.
  Gold alone: sweep -$4.71 a trade, Power of 3 -$0.4 to -$1.4 a trade.
- No costs: every version is about 0 (-0.03R to +0.02R, a coin flip); the costs alone make the loss. Sweep stops are
  tight (median 0.11 daily ATR), so the spread is a big share of them.
Status: FAILED (backtest). Nothing to build; `results/round93/*.pkl` must not be committed.
