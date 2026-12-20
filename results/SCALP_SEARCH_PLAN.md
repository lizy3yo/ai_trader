# Scalping search plan (written 2026-11-27, before any result)

User request: "tailor" an intraday / scalping strategy that made $100-200 a month on a $500 account in the past, then live
test it on demo for 2 months. Tailoring to the past is how the Nasdaq lead fooled us (great on 4 months, -0.06R over
2016-2026), so the search is allowed to tune freely on one period and must then survive two periods it never saw.

## Data and costs
- XM MT5 1-minute bars, late 2016 -> 2026-11 (the "Max bars in chart" limit was raised), `data/m1/<symbol>_m1.csv`.
- Markets: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, ETHUSD, US500Cash, US100Cash
  (+ US30Cash, GER40Cash if XM serves them).
- Signals on 5-minute bars built from the 1-minute bars; exits checked minute by minute (stop first if both in one minute).
- Costs: XM's recorded spread of each minute, paid on every trade (buy at ask, sell at bid). No overnight positions:
  every trade is flat by 16:55 New York (before the swap rollover).

## Periods
- BUILD 2017-01 -> 2022-12: tune anything.  CHECK 2023-01 -> 2024-12.  EXAM 2025-01 -> 2026-11, run once, never tuned on.

## Rule families (the grid is fixed here; times in New York)
1. Opening-range breakout: session opens Asia 19:00, London 03:00, NY 08:00 (FX/gold/crypto) or 09:30 (indices); range
   15/30/60 min; enter on a 5-min close beyond the range; stop 1/2 x ATR(14, 5-min); target 1/1.5/2 x stop; one per session.
2. Opening-range fade: first 5-min close back inside the range after a break; same stops/targets.
3. RSI(2) 5-min extreme fade with the 1-hour EMA(50) side: RSI below 5/10 (above 95/90); exit RSI back through 50, stop
   1.5/2.5 ATR, max 12 bars.
4. Bollinger fade: 5-min close beyond 2/2.5 SD of the 20-bar mean, exit at the mean, stop 1.5/2.5 ATR, max 12 bars.
5. Big 5-min bar (range > 2/3 x ATR): continuation and fade, stop 1 ATR, target 1/1.5 x stop.
6. Hour-of-day hold: each hour (24) x each side, enter at the hour's open, exit at its close.
7. Previous-day high / low: breakout continuation and sweep-fade (close back inside), stop 1/2 ATR, target 1/2 x stop.
8. Session VWAP stretch fade (VWAP from the session open): price beyond VWAP +/- 2/3 ATR -> fade to VWAP, stop 1.5 ATR.
9. 5-min Donchian breakout (20/48 bars) with the 1-hour EMA(50) side, stop 1.5 ATR, target 2 x stop.
10. First-hour momentum (indices and gold): direction of the first NY hour, held to 15:55; stop 1/2 ATR(1-hour).
Each family x parameters x market x (long / short / both) is one "config".

## Gates
- G1 BUILD: >= 250 trades, average >= +0.05R after costs, luck score (t) >= 3 counted per DAY, >= 4 of 6 years positive.
- G2 CHECK: average >= +0.03R and per-day t >= 1.5 in 2023-24, same direction as built.
- Luck control: about 14,000 configs; ~20 would clear G1 by chance (1 in 740 at t 3), so G1 alone proves nothing; G2 and
  the exam decide. The report lists how many configs passed each gate.
- G3 EXAM (once, only configs that passed G1 + G2, at most the best 10 by G2 per-day t): average > +0.03R, per-day t >= 2,
  at least half of the months positive.
- Money: configs that pass G3 are combined on a $500 account at 2% risk with XM minimum lots (one position per market);
  report monthly dollars. Target from the user: $100-200 a month. Only exam-passers go to the 2-month demo.
- If nothing passes G3: report it plainly. No re-tuning on the exam period.

## Result (2026-11-27): nothing passes - no exam run
`tools/scalp_search.py build` on 14 markets (10-12 years of XM 1-minute bars each): 6,404 configs.
- G1 (build 2017-22): **0** configs. Only 205 of 6,404 are even positive after costs; 6 reach t 2, none t 3.
- Best: GER40 previous-day breakout +0.11R, t 3.0 (just short), but 2023-24 -0.14R (t -2.4); GER40 London ORB +0.08-0.11R,
  2023-24 flat. Best per market: EURUSD -0.02R, GOLD -0.00R, US500 -0.01R, US100 +0.09R, US30 +0.05R, BTC -0.54R, ETH -0.41R.
- Why: XM's spread vs the typical 5-minute move (recent): ETH 1.3x, EURUSD 0.69x, BTC 0.52x, US500 0.18x, GOLD 0.10x.
  On FX and crypto the spread eats most of a 5-minute move; on gold and the indices no rule family had a lasting edge.
- No finalists, so the exam period (2025-26) was not used and stays unseen.

## Diagnostic: are the stops too narrow? (user question, 2026-11-27; `tools/stop_check.py`, BUILD 2017-22 only)
Gold, US500, US100, GER40, EURUSD; round-1 rules re-scored with stops up to 8-10 x ATR(5-min), and with zero spread.
- Real XM spread: median config -0.39R at a 1-ATR stop, -0.20R at 2, -0.13R at 3, -0.08R at 5, -0.05R at 8. Wider stops
  shrink the loss per R but never turn it positive; no config reaches t 3 at any stop width (best +0.02R at 8 ATR).
- Zero spread: median about 0 to +0.01R and 6-29 configs per stop width reach t 3 (in-sample), mostly 5-minute mean
  reversion (Bollinger / RSI(2) / big-bar fade), hour-of-day holds, ORB fades and previous-day breakouts on the indices:
  +0.01 to +0.14R before costs, -0.01 to -0.50R after.
- Answer: not the stops. The small edges exist before costs; XM Standard's spread is larger than them. A cheaper account
  (raw spread + commission) is the only lever left for short-term trading.
