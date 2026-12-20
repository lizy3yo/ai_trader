# Round 14 plan (written 2026-11-30, before any result)

Non-stop search, no questions (user). Scope: GOLD, 7 FX majors, BTC, ETH. Two day-trading families not tested before.
Common rules: XM 1-minute bars (`data/m1/`) with the XM spread floor, fill at the minute open, longs buy the ask, shorts
sell the bid, stop first on ties. All windows close before the 17:00 New York rollover (no swap). Protective stop =
2 x sigma, sigma = sd of the same clock window's price move over the previous 60 trading days; R = profit / sigma;
$ = R x $33. Per-day t uses the daily sum of R.

## A. Month-end London 4 pm fix hedging flow (Melvin & Prins 2015, J. Int. Money & Finance)
Investors who hedge foreign equity holdings rebalance the hedge at the month-end 4 pm London (WM/Reuters) fix:
when foreign equities beat US equities during the month the dollar tends to rise into the fix, and the reverse.
- Last business day (LBD) of each month = the last London date in the month with a 16:00 London minute.
- Signal at 09:00 London on the LBD: s = foreign index return - US500 return, each from the last XM 1-hour close before
  09:00 London on the previous month's LBD to the last close before 09:00 London today (XM index CFDs, used only as a
  signal; indices are not traded). Pairs: EURUSD <- EU50, GBPUSD <- UK100, USDJPY <- JP225, AUDUSD <- AUS200,
  NZDUSD <- AUS200, USDCHF <- EU50, USDCAD <- CA60 (from 2020-05; earlier months skipped).
- s > 0 -> dollar UP (short EURUSD / GBPUSD / AUDUSD / NZDUSD, long USDJPY / USDCHF / USDCAD); s < 0 -> dollar DOWN.
- Windows (London time, LBD): W1 10:00 -> 16:00 (into the fix); W2 14:00 -> 16:00; W3 16:05 -> 20:30 in the OPPOSITE
  direction (after-fix reversal). Threshold |s| > 0 or |s| >= 1%. 3 x 2 = 6 configs x 7 pairs + pooled.
Periods BUILD 2017-22, CHECK 2023-24, EXAM 2025-26 (index data ends 2026-11-06 -> last month-end 2026-10).
Gates (pooled 7 pairs): BUILD >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years up;
CHECK average >= +0.03R, t >= 1.5; EXAM average > +0.03R, t >= 2, >= half the months up.

## C. Crypto funding-settlement hour (BTC, ETH; Binance funding from `data/crypto_ext/`)
Funding is paid at 00:00 / 08:00 / 16:00 UTC; only 08:00 and 16:00 are used (XM's crypto spread is very wide near
00:00 UTC). Known 60 minutes before a settlement T: the last settled print (T - 8 h) and its rank among the previous 270
prints (90 days).
- C1 before the payment: rank >= q -> SHORT from T - 60 min to T (crowded longs close before paying); rank <= 1 - q -> LONG.
- C2 after the payment: rank >= q -> LONG from T to T + 60 min (that selling pressure is gone); rank <= 1 - q -> SHORT.
q in {0.80, 0.90} = 4 configs x (BTC, ETH, pooled).
Periods BUILD 2020-01-01 to 2022-12-31 (funding from 2019-09, 90-day warm-up), CHECK 2023-24, EXAM 2025-26.
Gates (pooled): BUILD >= 250 trades, average >= +0.05R, per-day t >= 3, >= 2 of 3 years up, both coins average > 0;
CHECK average >= +0.03R, t >= 1.5; EXAM average > +0.03R, t >= 2, >= half the months up.

EXAM is shown only for what passes BUILD and CHECK. Any pass gets the lot-size check at $1,650.
Tool: `tools/round14.py` -> `results/round14/results.txt`.

## Result (2026-11-30, `results/round14/results.txt`): FAILED, 0 pass
- A month-end 4 pm London fix hedging flow: 0 of 6. BUILD pooled -0.10 to +0.04R (day-t -0.9 to +0.4), no window or
  threshold works; pairs disagree (GBPUSD / USDCHF slightly up, USDJPY / NZDUSD / USDCAD down). CHECK 2023-24 was better
  (+0.03 to +0.14R) but far from the gate. The month-end equity-hedging flow is not tradable on XM prices in 2017-22.
- C crypto funding-settlement hour: 0 of 4, about -0.8R ($26) a trade in BOTH directions = cost. XM's BTC spread is about
  0.27% of price at every hour (the floor in 2021: 27 basis points) while the median 1-hour BTC move is 0.45%, so any
  1-hour crypto trade on XM gives away most of its move. Crypto on XM only works with multi-day holds (the Keltner bots).
