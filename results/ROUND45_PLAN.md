# Round 45 plan (written 2026-12-01, before any result): fade the push into the daily 4 pm London fix

Every day at 4 pm London the big FX benchmark (WM/Reuters fix) is set; banks executing client orders at that price push
the market in the 30 minutes before it, and research (Evans 2018; Melvin and Prins 2015) finds that the pre-fix move partly
reverses afterwards. Only the MONTH-END fix flow was tested here (round 14), not the daily reversal. Own design.
Markets: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD (XM minute data; London clock incl. its own DST).

## Rule
- Pre-fix move = bid close at 15:59 London minus bid close at 15:29 London.
- If |move| >= k x daily ATR (k = 0.10 or 0.15): at 16:05 London (after the fix window) trade against it (sell after a
  push up, buy after a push down) at that minute's open. Stop = the size of the move beyond the entry. Exit after
  **H30** = 30 minutes or **H60** = 60 minutes (time exit at that minute's open), unless stopped.
- 1R = the stop distance (the move); $ = R x $33; today's XM spreads; stop wins ties. Skip if the stop is under 3 spreads.
Candidates: 2 sizes x 2 holds = 4 (FX majors pooled).

## Pass (each candidate) - as round 42
1. BUILD 2017-22: >= 100 trades, average >= +0.05R, monthly t >= 2.0, >= 4 of 6 years up, >= 4 of 7 markets positive,
   beats >= 95% of 200 random-timing draws (same side, same stop in ATR, same hold, random day within +-60 days at the
   same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round45.py` -> `results/round45/results.txt`.

## Result (2026-12-01, `results/round45/results.txt`): 0 of 4 pass - loses strongly
Fading the push into the daily 4 pm London fix loses in every version and period: -0.14 to -0.21R a trade (t -3 to -15),
-$170 to -$360 a month across the 7 majors, 0 of 7 markets up. It is no better than random timing (random copies
-0.15 to -0.17R): there is no reliable post-fix reversal left at minute level, and the spread is a large part of a
stop the size of a 30-minute move. Status: FAILED. No bot written, live bots NOT changed.
