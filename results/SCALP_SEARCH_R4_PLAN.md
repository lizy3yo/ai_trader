# Search round 4: the same rule families on 1-hour and 4-hour bars (written 2026-11-27, before any result)

Why: the stop diagnostic and the EURUSD check showed real mean-reversion edges on 5-minute bars (big-candle fade,
Bollinger fade, RSI(2) fade: +0.05 to +0.10R, luck scores 10-13 BEFORE costs), but worth only ~0.3 pips a trade vs a
1.9-pip spread. FX breakouts lost everywhere (opposite side of the same effect). If the bounce grows with the bar size
while the spread stays ~1.9 pips, the edge may survive on 1-hour / 4-hour bars.

Everything as round 3 (`SCALP_SEARCH_R3_PLAN.md`, engine `tools/scalp_search3.py`): same 10 families and stop / target
grids, XM recorded spreads minute by minute, cost gate none / 10% / 5% of ATR, sides long / short / both, per market and
pooled over the 14 markets, flat by 16:55 NY (no swaps). Only the signal timeframe changes: 60 and 240 minutes
(the "12 bars" exits become 12 hours / 2 days, capped by the 16:55 flat).

Gates unchanged: G1 BUILD 2017-22 (>= 250 trades, avg >= +0.05R, per-day t >= 3, >= 4/6 years up), G2 CHECK 2023-24
(avg >= +0.03R, t >= 1.5), G3 EXAM 2025-26 once for the best 10 (avg > +0.03R, t >= 2, half the months up).
Exam-passers: double spread, neighbouring settings, money per month on $500 at 2%, a bot.

## Result (2026-11-28): 37,263 configs (2,637 pooled); G1 **0** -> no pass, no exam
Configs with a build luck score >= 3 all fail the "4 of 6 years positive" rule: ETH hour-of-day holds (17-22h NY long)
and ETH Donchian, carried by the 2017 / 2020-21 crypto booms in 1-2 years only, flat in 2023-24.
FX mean reversion on bigger bars does NOT keep its edge: best build average per pair on 1-hour / 4-hour bars +0.04R
(GBPUSD) down to -0.03R, none near significant. The 5-minute reversion edge is a very short-term effect that fades as
the bars grow, so it never gets big enough in pips to beat the 1.9-pip spread.
