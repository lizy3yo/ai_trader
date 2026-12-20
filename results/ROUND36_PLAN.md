# Round 36 plan (written 2026-12-01, before any result): small stop, big target at last week's / last month's high and low

The one high reward-to-risk setup that passed (round 28: crypto, first touch of the 20-day high/low, stop 0.25 ATR
beyond it, 30R target) works at a level many traders watch. Last week's and last month's highs and lows are the other
levels everyone watches. Same design, new levels. Own design, no questions.
Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, NY time).

## Entries (round 28 "C" design; days = 17:00-New-York days; weeks start Monday; months by calendar)
- **W1**: buy the first touch above LAST WEEK's high (sell below last week's low), only on days that opened inside it.
- **M1**: the same with LAST MONTH's high / low.
Stop = level -/+ 0.25 x daily ATR, one spread beyond; skip if the stop is under 3 spreads. Time limit 28 days.
Exits: 10R, 20R, 30R targets and a runner (trail 5R behind once +5R); 3R / 5R shown only. One trade at a time.
Today's XM costs (round 27 "today"), swaps per night, stop wins ties. $ = R x $33.
Candidates: 2 entries x 4 exits x 3 groups = 24.

## Pass - identical to round 28
1. BUILD 2017-22: >= 100 trades, average >= +0.20R, monthly t >= 2.0, >= 4 of 6 years up, more than half of the group's
   markets positive, beats >= 95% of 200 random-timing draws (same clock time on a random day within +-60 days, same side,
   same stop in ATR, same limit).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Lot-size check for any pass. Tool: `tools/round36.py` (round 28 engine) -> `results/round36/results.txt`.

## Result (2026-12-01, `results/round36/results.txt`): 0 of 24 pass
Only crypto W1 20R passes step 1 (2017-22: 430 trades, +1.11R, $220/month, t 3.94, beats random 96%) and then fails
2023-24 (+0.29R, t 0.71; needs 1.0). As in round 28, the random-timing copies make most of it (+0.75R): it is crypto's
trend, not the level. Crypto 30R versions: +1.36 / +1.47R in 2017-22 but beat random only 74-90%. Gold weekly 10R/20R are
positive in 2023-24 (+0.71 / +0.82R) but weak in 2017-22 (t 1.04 / 0.24). FX loses or is ~0. Status: FAILED.
No bot written, live bots NOT changed.
