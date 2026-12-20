# Gold levels search: Fibonacci, support / resistance, break-and-retest (written 2026-11-27, before any result)

User: build the best possible Fibonacci / support-resistance / reversal strategy, especially on gold. The YouTube versions
of these families failed; here they are designed objectively (no drawing by eye) the way they are most likely to work
on gold: with gold's trend, at clear levels, with a defined entry, stop and take profit.

Data: XM GOLD 1-minute bars 2015-2026, recorded spreads; signals on 15-minute, 1-hour or 4-hour bars; stop / target
checked minute by minute (stop first if both in one minute); XM's overnight swap charged for every 17:00 NY rollover
held (Wednesday x3). Max hold: 1 day (M15), 5 days (H1), 10 days (H4). R = the stop distance at entry.

## F1 Fibonacci pullback in a trend
Swing points = 3-bar fractals (known 3 bars later). Up-leg = a confirmed swing low L followed by a confirmed swing high
H, leg >= 1.5 x ATR(14). Trend: close above EMA(200) of the signal timeframe (variant: also above the daily EMA(50)).
Entry: the first bar after H whose low is inside the zone (50-61.8% or 38.2-61.8% of the leg) and that closes up
(close > open); buy the next open. Reset if price trades below L first. Stop: below the 78.6% level - 0.25 ATR, or below
L - 0.25 ATR. Target: back to H, or the 1.272 extension. Mirror for shorts in a downtrend.

## F2 Support / resistance rejection
Levels: previous NY day's high and low, previous week's high and low. Long: a bar pierces a support level by >= 0.1 ATR
and closes back above it in the upper half of its range; stop = bar low - 0.2 ATR; target 2R, 3R, or the nearest
opposite level (if >= 1R away). Trend filter variants: none / with the EMA(200) side only. Mirror for resistance.

## F3 Break and retest
A close above the previous day's high (below its low); then, within 24 bars, a bar touches the level and closes back on
the break side -> enter next open; stop = level - 1 ATR; target 2R or 3R. Trend filter none / EMA(200) side.

## Gates (as the other searches)
BUILD 2017-22: >= 150 trades, average >= +0.10R after costs, per-day luck score >= 3, >= 4 of 6 years positive.
CHECK 2023-24: average >= +0.05R, luck score >= 1.5. EXAM 2025-26 once for the best 10 at most: average > +0.05R,
luck score >= 1.5, half the months positive. Exam-passers: robustness (double spread, neighbouring settings, each side),
money per month at 2%, and a bot. Nothing passes -> say so plainly; no re-tuning on the exam years.

## Result (2026-11-27): nothing passes - no exam run
234 configs (3 families x settings x M15 / H1 / H4 x long / short / both). G1: **0**. Best build luck score 1.0 (H4 Fib
pullback, shorts, +0.09R, then -0.26R in 2023-24). Median config after costs: -0.04 to -0.20R per trade.
Before costs (zero spread, zero swap, H1): Fib pullback -0.07R (59% win but losses bigger than wins), support/resistance
rejection -0.01R, break-and-retest -0.00R. So these levels carry no edge on gold even for free; costs only make it worse.
The 2023-24 gold rally made some Fib long versions positive in CHECK (+0.10 to +0.37R) after losing in 2017-22 - a
market phase, not a rule. Gold's only proven edge stays the trend breakout (WHAT_WORKS 2B).
