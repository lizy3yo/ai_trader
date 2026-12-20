# Round 7 plan (written 2026-11-30, before any result)

Non-stop search (user, 2026-11-30). Scope set by the user before any result: "only the gold, major pairs, btc, eth" ->
markets GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD; US indices are out of scope, so C is dropped. Three ideas not in `results/yt_hunt/TESTED_FAMILIES.md`. (FX carry was considered and
dropped: only today's XM swaps are stored, and swap rates changed a lot over 2017-26, so a carry backtest would be wrong.)

Common: XM 1-minute bars (bid) in New York time with the XM spread floor of round 6 (`tools/intraday_r6.load_min`); bot
fill = next minute's open; longs buy the ask; stop first on ties; targets fill on a touch. Overnight swaps at XM's current
rates, the convention of `tools/rsi2_lower_tf.py` (crypto scaled by price: BTC ref $75,930, ETH ref $2,235.8; crypto every
night, others triple on the MT5 triple day). Periods BUILD 2017-22, CHECK 2023-24, EXAM 2025-26 (shown only for what passes
BUILD + CHECK). 1R = $33.

## A. Bitcoin "CME gap fill" (popular crypto claim: gaps between CME futures' Friday close and Sunday open get filled)
CME bitcoin futures stop Friday 17:00 New York and reopen Sunday 18:00. Gap = BTC price at Sunday 18:00 - BTC close of
Friday 16:59. If |gap| >= g x ATR (14-day average daily high-low, past only), trade toward the Friday price at the next
minute: target = the Friday close ("gap filled"), stop = s x |gap| beyond the entry, exit Friday 16:55 if neither.
g in {0.10, 0.25, 0.50} x s in {1, 2} = 6 configs. BTC from 2018 (CME futures began December 2017); ETH as a second market.
Gate (weekly rule): BTC 2018-22 >= 100 trades, average >= +0.05R, per-trade t >= 3, >= 3 of 5 years positive; CHECK
average >= +0.03R, t >= 1.5; ETH 2021-26 average > 0; EXAM average > +0.03R, t >= 2. Also reported: how often the gap fills.

## B. Weekly opening-range breakout (Crabel)
Week range = high / low from Sunday 17:00 to Monday 17:00 New York (the first trading day). From Monday 17:00 to Friday
16:00, the first touch of the range high (ask) -> long, low (bid) -> short (both in one minute -> none); exit Friday 16:00.
B1 stop at the other side of the range; B2 stop at the range middle; B3 stop at the middle and target = one range width
beyond the level. One trade a week per market. 10 in-scope markets + pooled = 33 tests.
Gate: single market >= 150 BUILD trades (one a week), otherwise the round-5 gates (average >= +0.05R, per-day t >= 3,
>= 4 of 6 years; CHECK >= +0.03R, t >= 1.5; EXAM > +0.03R, t >= 2, half the months up).

## C. (dropped - US indices out of scope) Breakout retest entry (US100 / US500 volatility breakout)
Same signal as the breakout bot (09:30 open +/- 0.5 x yesterday's session range). Instead of buying at once, a limit order
waits for a pullback until 13:00: C1 at the breakout level, C2 halfway between the level and the open, C3 at the session
VWAP. Limit fills need a one-point trade-through (round 5 rule). Stop at the open (max 2 units), flat 15:55, one trade a day.
Pass (as the other breakout variants): on BOTH indices in BUILD and CHECK (then EXAM), dollars a month at $33 risk above the
plain breakout AND risk-adjusted return at least as high.

Tool: `tools/round7.py` -> `results/round7/results.txt`.

## Result (2026-11-30, `results/round7/results.txt`): FAILED, 0 pass
- A Bitcoin CME-gap fill: the claim is false on XM prices. Gaps filled within the week only 31-47% of the time before the
  stop; every setting loses in 2018-22 (-0.15 to -0.50R, t down to -6.0, 0 of 5 years up), in 2023-24 and on ETH.
  The losses are large and consistent, which suggests gaps tend to CONTINUE; that idea is new and is tested in round 8 on
  the 2025-26 data only (2018-24 already seen here).
- B weekly opening-range breakout (gold, 7 majors, BTC, ETH): 0 of 33; pooled -0.05 to -0.12R in 2017-22. Best single
  markets (USDCHF / ETH +0.04-0.05R) are noise (t < 0.6).
- C dropped before running (US indices out of the user's scope).
