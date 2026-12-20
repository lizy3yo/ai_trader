# XM account check: Micro lots and the Ultra Low account (written 2026-11-29, before any re-test result)

User: "Yes, check it" (whether an XM Micro account unlocks the gold and S&P bots at $500).

## What XM's own website shows today (xm.com, read 2026-11-29)
- Account types: **Standard, Ultra Low, Shares**. There is no separate "Micro account" any more; both Standard and
  Ultra Low list a **"Micro Account Option"** (ticked). Both: $5 minimum deposit, leverage up to 1000:1, stop-out 20%,
  no commission. Standard has the deposit bonus; Ultra Low has no bonus, offers a swap-free option and says "even lower
  swap fees". Ultra Low symbols carry a `#` (GOLD#, EURUSD#, US100Cash#).
- XM does NOT publish micro contract sizes (lot size, minimum volume) on the site. Third-party pages say a micro lot is
  1,000 units of FX and the MT5 minimum is 0.1 micro lot, but say nothing reliable for gold, indices or crypto. The only
  reliable source is the symbol specification inside a Micro MT5 account, so the min-lot question needs a Micro demo
  login (only the user can open one); then `tools/export_bars.py` / `tools/lot_check.py` read its specs read-only.
- **Average spreads, Standard -> Ultra Low** (XM's tables): GOLD 5.5 -> 3.0, SILVER 7.0 -> 5.0, EURUSD 2.0 -> 1.1,
  GBPUSD 2.4 -> 1.3, USDJPY 2.5 -> 1.3, USDCHF 2.6 -> 1.5, AUDUSD 2.4 -> 1.4, NZDUSD 2.9 -> 2.1 (USDCAD not listed),
  US30 6.01 -> 4.02, US100 2.90 -> 1.97, US500 0.80 -> 0.65, US2000 1.00 -> 0.55, UK100 2.73 -> 2.03, GER40 2.99 -> 2.10,
  FRA40 2.39 -> 1.89, JP225 9 -> 6, HK50 11 -> 8, BTCUSD 40 -> 15, ETHUSD 3 -> 1.9.
  XM's Standard figures match the spreads recorded in this project (e.g. US100 ~2.9 points), so the ratios are used.

## Re-test (fixed now): every cost-limited search again at Ultra Low spreads
Every earlier search was costed with Standard spreads. Spread factor k per market = Ultra Low / Standard average:
EURUSD 0.55, GBPUSD 0.54, USDJPY 0.52, USDCHF 0.58, USDCAD 0.58 (mean of the majors, not listed), AUDUSD 0.58,
NZDUSD 0.72, GOLD 0.55, SILVER 0.71, BTCUSD 0.375, ETHUSD 0.63, US500 0.81, US100 0.68, US30 0.67, US2000 0.55,
GER40 0.70, UK100 0.74, FRA40 0.79, EU50 0.70 (not listed), JP225 0.67, HK50 0.73, AUS200 0.70 (not listed),
CA60 0.70 (not listed). Recorded spreads minute by minute x k. Swaps unchanged (Standard), which is harsh.
1. **Round 3 (5 / 15-minute) and round 4 (1-hour / 4-hour) scalping searches**, 14 markets, all ~97k configs, same
   engine (`tools/scalp_search3.py`, spread x k) and the SAME gates: G1 BUILD 2017-22 (>= 250 trades, avg >= +0.05R,
   per-day t >= 3, >= 4 of 6 years up), G2 CHECK 2023-24 (avg >= +0.03R, t >= 1.5), G3 EXAM 2025-26 once for the best 10
   G2 survivors (avg > +0.03R, t >= 2, half the months up).
2. **The 102-rule library** (1h / 4h / D, 22 markets, `data/adaptive/trades.pkl`): R at spread k is read off the stored
   1x and 2x spread results (R_k = R + (1 - k)(R - R2)); per market x entry BUILD 2017-22 t >= 3 (>= 60 trades) ->
   CHECK 2023-24 > 0 and t >= 1.5 -> EXAM 2025-26 > 0. Survivors are re-simulated exactly at spread k.
3. **The 7-bot income system**: how much the lower spread adds per trade and per month.
Known limits: XM's "average spread" is its own figure; the hour-by-hour pattern is assumed to scale the same way.
A pass here is a pass only for an Ultra Low account and needs a demo check of the real `#` spreads first.

## Result (2026-11-29, `results/ultra_low_library.txt`, `results/ultra_low_income.txt`, `results/scalp3_ul/`, `results/scalp4_ul/`)
1. **Scalping searches at Ultra Low spreads: FAILED.** Round 3 (5 / 15 min, 59,556 configs): G1 19 (18 at Standard),
   G2 1 = previous-day high breakout, longs, pooled over 14 markets, 5 min, stop 1.5 / target 1.5, cost gate 10%
   (BUILD +0.098R t 3.1, CHECK +0.096R t 1.7). Its one exam 2025-26: 747 trades, **-0.06R, t -1.3, 35% of months up**
   -> fail (the same idea failed its Standard-spread exam with -0.10R). Round 4 (1 h / 4 h, 37,263 configs): G1 1, G2 0.
2. **Rule library (102 rules x 22 markets, 1h / 4h / D): FAILED.** 0 build survivors at Standard and at Ultra Low. The
   lower spread adds +0.01 to +0.05R a trade on FX / gold 1-hour rules (BTC 4-hour +0.10R) - not enough to make any pass.
3. **Income system (V1, 2% each, 2017-2026):** each trade gains only +0.002 to +0.018R (its stops are wide next to the
   spread). $500: $41 -> $46 a month; $1,000: $102 -> $112; $2,000: $230 -> $249; worst drop 29% -> 26%. Lower Ultra Low
   swaps (not modelled) would add a little more for the gold bot.
4. **Micro lots:** still unknown - XM does not publish the micro contract sizes. Needs an XM Micro demo login.
Verdict: Ultra Low is cheaper for the bots we already run (about +10% money a month, no bonus) but its lower spread does
NOT turn any failed short-term strategy into a working one.
