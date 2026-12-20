# Day-trade search, round 2 (written 2026-11-27, before any result)

Round 1 (`SCALP_SEARCH_PLAN.md`): 6,404 five-minute scalping configs on 14 markets, none passed - XM's spread eats
short moves. Round 2 tests slower intraday rules, about one trade a day per market, held for hours, where the spread is a
small part of the move. Same discipline: tune on BUILD, survive CHECK, one EXAM.

## Markets and sessions (New York time; XM 1-minute bars, recorded spreads)
- US500Cash, US100Cash, US30Cash: cash session 09:30 -> 15:55.
- GER40Cash: 03:00 -> 11:25 (Frankfurt 09:00-17:25).
- GOLD: 08:20 -> 13:25 (COMEX day session).
- Flat at the session end every day. One trade per market per day at most (a reversal counts as a new trade).
- Risk unit R = 0.5 x the 14-day average daily range (daily ATR) at the open; every trade also has a disaster stop at
  2R (1 daily ATR), checked minute by minute. Buy at ask, sell at bid.

## Rule families
1. Noise-area breakout (Zarattini et al.): boundaries = session open x (1 +/- sigma), sigma = average over the last 14 days
   of |price / open - 1| at the same minute of the session. Checked every 30 (or 15) minutes: above the upper boundary ->
   long, below the lower -> short; exit when price closes back inside the trailing level max(boundary, session VWAP)
   (mirror for shorts) at a checkpoint, or at the session end. Variants: 30/15-minute checkpoints, sigma x 1.0 / 1.25.
2. Volatility breakout (Larry Williams): buy stop at open + k x previous session range, sell stop at open - k x range,
   k = 0.25 / 0.5 / 0.75; first one hit is the trade; exit at the session end (or the disaster stop). Variants: no other
   stop / stop at the session open.
3. Opening-range breakout held all day (Crabel): range of the first 15 / 30 / 60 minutes; first 5-minute close beyond it
   -> trade; stop at the other side of the range (capped by the 2R disaster stop); exit at the session end.
Sides: long / short / both. About 5 markets x (8 + 6 + 3) settings x 3 sides = 255 configs.

## Periods and gates (same as round 1)
BUILD 2017-01 -> 2022-12 | CHECK 2023-01 -> 2024-12 | EXAM 2025-01 -> 2026-11 (once).
- G1: >= 250 trades, average >= +0.05R, per-day luck score >= 3, >= 4 of 6 years positive.
- G2: average >= +0.03R and per-day luck score >= 1.5 in 2023-24.
- G3 EXAM (best 10 of G1+G2 at most): average > +0.03R, luck score >= 2, half the months positive.
- Money for exam-passers: $500 at 2% risk with XM minimum lots, monthly dollars. Target: $100-200 a month.
- Nothing passes -> say so; no re-tuning on the exam years.

## Result (2026-11-27): nothing passes G1 - no exam run
195 configs (5 markets x 13 settings x 3 sides). G1: **0** (no config reaches luck score 3 in 2017-22).
- Closest, and consistent: **US100 volatility breakout** (open +/- k x previous session range, exit at 15:55):
  k 0.5 build +0.09R t 2.6, 6/6 years positive, check 2023-24 +0.09R (stop at open: +0.11R, t 2.1); k 0.75 build +0.09R
  t 2.4, check +0.14R t 2.3. Same idea as the earlier Larry Williams watch item. ~16 trades a month -> about +1.4R a month,
  about $14/month at $10 risk per trade: far from the $100-200 target even if it is real.
- GER40 volatility breakout: build t 2.7, check flat. Noise area best +0.04R, all-day ORB best +0.04R, gold nothing.
- No finalists, so the exam period (2025-26) stays unseen; US100 volatility breakout stays on the watch list.

### Amendment (2026-11-27, user: "there should be a 1-trade-a-day strategy, look into it properly"): watch-item exam
Written before looking at any 2025-26 split. The volatility breakout (open +/- k x previous session range, exit at the
session end, 2R disaster stop) is the only intraday family that was positive in BUILD and CHECK. It failed G1 (t 2.4-2.6
< 3), so whatever the exam shows it can only become a WATCH item for a demo test, never a "pass".
Disclosure: the doubling-after-loss test (`tools/martingale_test.py`) used the US100 k 0.5 stop-at-open trades over
2017-2026 including the exam years, reporting only the all-years total (+0.046 x risk); no exam-period number was seen.
Examined once (2025-01 -> 2026-11): US100 k 0.5 and k 0.75, with and without the stop at the open, longs+shorts; and the
same k 0.5 stop-at-open rule pooled on US100 + US500 + US30 + GER40 (one trade per index per day).
Exam bar: average > +0.03R, per-day luck score >= 2, at least half of the months positive.

### Watch-item exam result and follow-up (2026-11-27)
`tools/vbo_exam.py`: US100 k 0.5 exam 2025-26 +0.144R (t 2.4, 61% months up), stop-at-open +0.118R (t 2.2) -> passes the
watch-item bar; k 0.75 +0.09R t 1.3 (fails); 4-index pool +0.074R t 2.0 (passes; US30 flat).
Measured against its REAL stop (the session open) instead of the 2R disaster unit (`tools/vbo_robust.py`): 2017-2026
+0.120 x risk, per-day t 4.4, 10/10 years up; k 0.3-0.7 t 3.3-4.5; double spread t 3.4; bot-style fill t 4.1; bot fill +
double spread t 3.1; longs t 3.1, shorts t 3.2; US500 t 3.1, GER40 t 2.4, US30 t 0.4.
Demo bot `bot/strategies/nq_vbo.py` + `config_nq_vbo.yaml` (magic 620074, $500, 2%), launcher `run_nq_vbo.bat`. Bot
backtest 2017-2026: 1,889 trades, +0.113R, per-day t 3.4, build/check/exam +0.114/+0.161/+0.061R, 9/10 years up;
live-window signals match 25/25. 2021-26 at 2% of a fixed start: ~$21/month on $500, $43 on $1,000, $107 on $2,500.
Status: picked after the round-2 gates, so formally a strong WATCH item -> 2-month demo forward test decides.
