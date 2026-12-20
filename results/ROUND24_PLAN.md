# Round 24 plan (written 2026-11-30, before any result)

Own designs, no questions. Rounds 22-23 failed. Two relative-value trend ideas, none in TESTED_FAMILIES:
single-pair FX trend rules fail because each pair carries the noise of two currencies. The cleanest FX trends are the
dollar's own multi-month swings (2018, 2021-22, 2024-25), and the cleanest metal trend is the gold/silver ratio (silver's
industrial cycle vs gold's money role). Trading the factor as a basket cancels the noise of the single legs.

Daily sessions end at 17:00 New York (XM 1-hour bars). Signal at a session's close, every leg traded at the next session's
first open; exit at the next session's first open after the exit signal. Exact XM fills per leg (buy the ask, sell the bid,
spread floor) and XM swaps per leg. Basket result = average net log return of its legs; R = that / (3 x ATR of the index),
ATR = Wilder average (24 days) of the index's absolute daily change. $ = R x $33.
Keltner on the index: middle = EMA(n); enter on the first close beyond middle +- k x ATR; exit when a close crosses back over
the middle; stop when a close is 3 x ATR beyond the entry index level. Both directions.

## A. US-dollar basket trend (7 majors)
USD index = average of +ln(USDJPY, USDCHF, USDCAD) and -ln(EURUSD, GBPUSD, AUDUSD, NZDUSD). Long USD = buy USDJPY / USDCHF /
USDCAD and sell EURUSD / GBPUSD / AUDUSD / NZDUSD, equal money in each leg; short USD the opposite.
- A1: Keltner n 24, k 2.   - A2: Keltner n 50, k 2.5.

## B. Gold / silver ratio trend
Index = ln(GOLD) - ln(SILVER). Long ratio = buy gold, sell silver (equal money); short ratio the opposite.
- B1: Keltner n 24, k 2.   - B2: Keltner n 50, k 2.5.

## Pass (each variant) - ALL of:
BUILD 2017-22: >= 30 trades, average >= +0.20R, monthly t >= 2.0, long side and short side both average > 0;
CHECK 2023-24: average > 0; EXAM 2025-26 (shown only if BUILD and CHECK pass): average > 0 and $/month > 0.
Lot check at $1,650 for any pass (7 or 2 legs at once must each fit the minimum lot).
Tool: `tools/round24.py` -> `results/round24/results.txt`.

## Result (2026-11-30, `results/round24/results.txt`): 0 of 4 pass
- A1 US-dollar basket Keltner 24/2: 83 trades -0.21R (2017-22; short-USD side -0.41R), 2023-24 +0.09R. A2 50/2.5: -0.24R.
- B1 gold/silver ratio Keltner 24/2: -0.47R (2017-22), -0.55R (2023-24); B2: -0.82R / -0.98R. Ratio breakouts snap back
  (only 2020 made money); this is NOT a pass for a fade either (round 9's ratio fades lost in 2017-22).
