# Round 8 plan (written 2026-11-30, before any result)

Non-stop search; scope (user): GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD.
Common rules as round 7 (`results/INTRADAY_R7_PLAN.md`): XM 1-minute bars with the XM spread floor, bot fill at the next
minute / bar open, longs buy the ask, stop first on ties, XM swaps at current rates (crypto scaled by price, every night).
BUILD 2017-22, CHECK 2023-24, EXAM 2025-26 (shown only for what passes BUILD + CHECK). Gates (single market / pooled):
G1 BUILD >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years up; G2 CHECK >= +0.03R, t >= 1.5;
G3 EXAM > +0.03R, t >= 2, half the months up. 1R = $33.

## A. Crypto weekend-gap CONTINUATION (idea suggested by round 7's data -> exam-only test)
Round 7 showed BTC / ETH weekend gaps rarely fill. Rule: gap = price at Sunday 18:00 NY - Friday 16:59 close; if |gap| >=
g x ATR(14-day average daily range), enter IN the gap's direction at the next minute; stop at the Friday close (gap filled);
no target; exit next Friday 16:55. g in {0.10, 0.25, 0.50}. Because 2018-24 was used in round 7, only 2025-26 counts:
pass if BTC 2025-26 average >= +0.05R with per-trade t >= 2 AND ETH 2025-26 average > 0. 2018-24 is printed for information.

## B. Variance-ratio regime switch (trend vs mean reversion), H1 and H4 bars
Regime at each signal: variance ratio VR = var(4-bar returns) / (4 x var(1-bar returns)) over the last 120 bars (past only).
- VR > 1.1 (trending): close above the prior 20-bar high -> long (below the 20-bar low -> short); exit when the close
  crosses the prior 10-bar channel the other way; stop 2 x ATR(14).
- VR < 0.9 (choppy): close below the lower Bollinger band (20, 2 SD) -> long (above the upper -> short); exit at a close
  back through the 20-bar mean or after 20 bars; stop 2 x ATR(14).
- Otherwise no new trade. One position per market. Entries and exits at the next bar's open.
Gated: SWITCH on H1 and H4 (2 configs x 10 markets + pooled = 22 tests). Controls (not gated): the trend rule alone and
the fade rule alone, to show whether the switch adds anything.

## C. Market intraday momentum at settlement times (Baltussen, Da, Lammers & Martens 2021, JFE)
"Close" = GOLD 13:30 NY (COMEX settlement), FX majors 15:00 NY (CME FX futures settlement), BTC / ETH 00:00 UTC (the crypto
daily close). Signal r = price W minutes before today's close / price at the previous trading day's close - 1. Trade the
last W minutes before the close in the direction of r; exit at the close. Protective stop 2 x sigma, where sigma = the sd
of that window's return over the previous 60 days (in price); R = profit / sigma.
W in {30, 60} x threshold {none, |r| > 1 x sd of r over the previous 60 days} = 4 configs x 10 markets + pooled = 44 tests.

Tool: `tools/round8.py` -> `results/round8/results.txt`.

## Result (2026-11-30, `results/round8/results.txt`): FAILED, 0 pass
- A crypto weekend-gap continuation: 2025-26 BTC -0.14 to -0.28R, ETH -0.23 to -0.45R -> fail. Gaps neither fill
  (round 7) nor continue: weekend gaps are noise on XM prices.
- B variance-ratio regime switch: 0 of 22; H1 pooled -0.22R, H4 -0.17R in 2017-22. The switch is worse than either rule
  alone (H4 trend-only pooled -0.00R, fade-only -0.17R). Only the BTC / ETH 4-hour trend rule is positive (+0.33 to +0.35R,
  t 1.6-1.9) = the crypto trend edge the Keltner bots already trade.
- C market intraday momentum at settlement: 0 of 44; FX -0.1 to -0.55R, gold -0.16 to +0.03R, crypto -0.8 to -1.6R.
  Note: XM's recorded BTC spread around the crypto daily close (00:00 UTC) was very wide (median $128 on a $9,700 price in
  2020, ~1.3%), so trading at that hour on XM is costly by itself.
