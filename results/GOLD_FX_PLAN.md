# Gold and major-forex search (written 2026-11-27, before any result)

User: find a gold or major-forex strategy with a real edge, proper entry / stop / take profit, profitable in the past
and likely in the present. Known so far: gold trend breakout passes (bot config.yaml); every gold / FX scalp and the
27,580 round-20 FX setups failed because the spread is 0.5-1.2x a 1-5 minute move. So this search only uses holds of
hours, where the spread is a small share of the move, and known flows.

Data: XM 1-minute bars 2015-2026 with recorded spreads (`data/m1/`). Trading "day" = 17:00 -> 17:00 New York, so no
position crosses the 17:00 swap rollover. Buy at ask, sell at bid. BUILD 2017-22 / CHECK 2023-24 / EXAM 2025-26 once.

## Family A - session drift (fixed time windows)
Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD.
Enter at the open of NY hour h (every hour of the trading day), hold L = 2 / 4 / 6 / 8 hours (exit at the close of the
last hour, never past 16:59 NY), long or short. Stop: 1.5 x the 14-day average daily range from the entry (checked
minute by minute); take profit: none in the base version, plus a version with a 2R target (R = 0.5 x the daily range,
stop 1R). About 9 markets x ~150 windows x 2 sides x 2 exits = ~5,400 configs.

## Family B - month-end London-fix flow (7 USD majors)
Last NY business day of each month. Signal: US500 month-to-date return at entry time > 0 -> buy USD (sell EURUSD,
GBPUSD, AUDUSD, NZDUSD; buy USDJPY, USDCHF, USDCAD); < 0 -> sell USD. Entry 08:00 or 10:00 NY, exit 11:00 NY
(= the 16:00 London fix) or 10:59; stop 1 x the 14-day average daily range. Also the post-fix reversal (11:00 -> 15:00,
opposite side). Scored pooled over the 7 pairs (one trade per pair per month-end).

## Gates (as the scalping rounds)
G1 BUILD: >= 250 trades (family B: >= 150 pooled), average >= +0.05R after costs, per-day luck score >= 3 (family B:
pooled t >= 3), >= 4 of 6 years positive.  G2 CHECK: average >= +0.03R and luck score >= 1.5.
G3 EXAM once (best 10 of G1+G2 at most): average > +0.03R, luck score >= 2, half the months positive.
Exam-passers get the usual robustness (double spread, neighbouring hours / lengths, each side) and a bot.
Nothing passes -> report it; no re-tuning on the exam years.

## Result A + B (2026-11-27): nothing passes
Session drift: 2,880 configs, G1 0 (only 14 positive after costs; best EURUSD 11h->15h NY short +0.03R, t 1.9).
Month-end fix: 497 build trades, -0.13 to +0.00R in 2017-22 and -0.07 to -0.31R in 2023-24 (4 variants): no edge.

## Family C (added after A + B, before running it): the volatility breakout on gold and the 7 majors
The one intraday rule that replicated (US100 / US500, `VBO_EXPAND_PLAN.md`), UNCHANGED: levels = session open +/- 0.5 x
the previous session's range; first touch -> trade; stop at the session open (max 1 x the 14-day average range); no
target; flat at 16:55 NY. Two session opens per market (NY time): London 03:00 and New York 08:00, both flat 16:55.
GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD = 16 tries. Join rule as VBO_EXPAND: per-day luck score
>= 2 over 2017-26, positive in each of BUILD, CHECK and EXAM, and positive with the bot-style fill.

## Result C (2026-11-27): nothing joins
Gold: London +0.011 x risk (t 0.4), NY +0.034 (t 1.2, exam -0.018, bot fill -0.008). Forex majors: every pair x session
is flat or losing (EURUSD/GBPUSD/USDJPY about 0; USDCHF, USDCAD, AUDUSD, NZDUSD -0.04 to -0.17, t down to -6.7): intraday
FX tends to reverse after a range break. A "fade the FX breakout" rule is suggested by these numbers, but it was seen on
all three periods (including the exam), so it cannot be tested cleanly here - only a forward test could judge it.
Verdict: no new gold or forex edge. The gold trend breakout (WHAT_WORKS 2B) remains the only gold strategy that passes.
