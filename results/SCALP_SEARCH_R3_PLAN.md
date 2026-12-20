# Scalping search, round 3 (written 2026-11-27, before any result)

Rounds 1-2 found nothing after XM Standard costs; the stop diagnostic showed small edges BEFORE costs (5-minute mean
reversion, index ORB fades / previous-day breakouts, hour-of-day holds: +0.01 to +0.14R) that the spread erases.
Round 3 attacks the cost side, aiming at many good-quality trades (user target: $50-200 a month on $500).

## What changes vs round 1 (everything else identical: data, XM recorded spreads, minute-by-minute exits, flat 16:55 NY)
1. Timeframes: 5-minute and 15-minute signal bars (bigger moves, same spread). 1-minute is left out: the spread is
   0.9-1.2x the typical 1-minute move on FX and the costs per R are the worst (round-1 deep dive).
2. Cost gate: a signal is taken only when the spread at the signal is <= g x ATR(14) of the signal timeframe,
   g in {none, 0.10, 0.05}. This keeps trades to moments when the move is big compared with the cost.
3. Stops for the stop/target families: 1.5 / 2.5 / 4 x ATR (round 1 used 1 / 2); exit-rule families 2.5 / 4 x ATR.
4. Pooled configs: each family x settings x side x timeframe x gate is also scored as ONE strategy traded on all 14
   markets at once (one trade per market at a time), so a small edge that repeats everywhere gets many trades.
   Per-market configs are scored too.

## Gates (as round 1)
BUILD 2017-22 / CHECK 2023-24 / EXAM 2025-26 once.
- G1: >= 250 trades, average >= +0.05R after costs, per-day luck score >= 3, >= 4 of 6 years positive.
- G2: average >= +0.03R and per-day luck score >= 1.5 in 2023-24.
- G3 EXAM: the best 10 of G1+G2 at most (pooled ones first): average > +0.03R, luck score >= 2, half the months positive.
- Many-tries warning: tens of thousands of configs; G1 alone proves nothing.

## Money and the doubling test
- Exam-passers: $500 at 2% risk with XM minimum lots, monthly dollars (target $50-200).
- Doubling after a loss (user idea, tested separately, not replacing 2% sizing): $10 first trade, after each loss double
  ($20, $40, $80, ...), after a win back to $10. Run on (a) every exam-passer and (b) the best available trade list
  (US100 volatility breakout watch item) over 2017-2026: final balance, worst drop, longest losing streak, and how often a
  $500 account is wiped out (the next doubled stake is larger than what is left). Reported as is, whatever it shows.

## Result (2026-11-27): 59,556 configs (3,996 pooled); G1 18; G1 + G2 **0** -> no pass
All 18 G1 configs are GER40 or pooled previous-day breakouts (plus one pooled Asia ORB and one pooled Donchian). With the
cost gate the check period has few trades (spreads were wider vs ATR in 2023-24), so none reaches t 1.5 there.
Most consistent near-miss: pooled previous-day HIGH breakout, longs only, 5-min, stop 1.5 ATR, target 2R, gate 10%:
build 1,148 trades +0.16R t 3.7, 6/6 years up; check 260 trades +0.08R t 0.7.

### Amendment (written after the check results, before the exam): one watch-item exam
That single config goes to the 2025-26 exam once, as a watch-item check only. Because it failed G2 it cannot become a
"pass" whatever the exam shows; a good exam (avg > +0.03R, t >= 2, half the months up) makes it a candidate for a demo
watch test, nothing more. Nothing else is examined.

### Watch-item exam result (2025-01 -> 2026-11): FAIL
396 trades (1.5 a day across markets), -0.10R per trade, per-day t -1.4, only 26% of months positive. The previous-day
breakout edge of 2017-22 has faded. Round 3 ends with nothing for a demo test.
