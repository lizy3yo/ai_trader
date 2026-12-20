# Round 97 plan (written 2026-12-06, before any result of this round): social-media strategies - First Red Day and ADR exhaustion

The user: "continue finding more strategies, you can check online ... facebook ... tiktok". A web survey of TikTok /
Facebook / Instagram / Reddit / X write-ups (2025-26) found ~80% repackaged ICT (already tested). Two popular rule sets
are NOT in the tested list: Stacey Burke's "First Red Day / First Green Day" three-day setup and the "ADR exhaustion"
fade. Both are tested here as written, with spreads. Own design where the posts are vague; no questions.

## Data, periods, costs
GOLD, 7 FX majors, BTCUSD, ETHUSD; XM minute data, New York clock, trading day 17:00 -> 17:00 New York. BUILD 2017-22,
CHECK 2023-24, EXAM 2025-26. Today's XM spread (round 27 "today"), also 1.5 x spread and no costs. Longs fill at the ask
and exit at the bid (shorts the mirror); swaps on rollovers. Daily ATR(14) and ADR(10) from trading-day bars, known
before the day. $ = R x $33 (the $1,650 demo at 2%). One trade a market a day per family.

## A. First Red Day (sell) / First Green Day (buy) - Stacey Burke (TraderLoft / TradeZella playbooks)
- Day 1 closes above the previous week's high (week = Monday-Friday trading days).
- Day 2 closes below its own open (red) with a smaller range than day 1.
- Day 3, inside a 3-hour window - LON 02:00-04:59 or NY 08:00-10:59 New York: price makes a new high of the day (above
  the day's high before the window); then the first 5-minute close below the 5-minute EMA(20) -> sell at the next minute.
- Stop: the highest high since the window opened + 0.05 daily ATR (at least 0.1 ATR from the entry).
- Exits: A1 target 2.5R (the post's 20-pip stop / 50-pip target ratio), out after 3 hours; A2 no target, out after 3
  hours; A3 (FX only, the post's numbers) stop 20 pips, target 50 pips, out after 3 hours. All out by 16:00 New York.
- First Green Day = the mirror (day 1 closes below the previous week's low, day 2 green and smaller, day 3 new low ->
  5-minute close above EMA 20 -> buy).
Tries: 2 windows x (A1, A2) x 3 groups + A3 x 2 windows (FX) = 14.

## B. ADR exhaustion fade (TradingView "ADR" scripts, FXNX gold write-up)
- ADR = average daily range of the 10 days before. From 01:00 to 14:59 New York, on 15-minute bars: when the day's
  move from its low so far reaches k x ADR (a 15-minute high >= day low + k x ADR), the first 15-minute close back below
  that level -> sell at the next minute (mirror: from the day's high, buy). k = 1.0 or 1.5.
- Stop: the day's high so far + 0.05 daily ATR (at least 0.1 ATR from the entry).
- Exits: B1 target 50% of ADR back from the entry; B2 target 2R. Out at 16:00 New York.
Tries: 2 k x 2 exits x 3 groups = 12.

## Works if (per group: GOLD, FX = 7 majors pooled, CRYPTO = BTC + ETH pooled; 26 tries)
BUILD: n >= 300 (GOLD: n >= 100), average R > 0 with t >= 2; CHECK > 0; EXAM > 0; > 0 at 1.5 x spread in all three;
then beats random timing (same side, same clock time, same stop and target in daily ATR, same time limit, random day
+-60 days, 200 draws) in >= 90% in BUILD and in CHECK + EXAM. Verdict "works (backtest)" only if all hold.

## Reported
Per try: trades a year, win %, average R with costs / no costs, $ a trade, $ a week, BUILD / CHECK / EXAM, 1.5 x
spread. How often day 3 really reverses after an FRD / FGD (share of days closing below day 2's close).

Tool: `tools/round97.py` -> `results/round97/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-06, `results/round97/results.txt`): FAILED - both social-media rules lose; the "reversal day" usually isn't one
- Gate: **0 of 26 pass** (none even passes BUILD).
- A. First Red / Green Day: after the setup, day 3 closes the expected way on only **28%** of 1,845 traded days - once
  price makes a new high of the day, the old trend mostly carries on. FX (the post's home market, ~60-70 trades a year
  per window): -$2 to -$9 a trade in every period; the post's own 20-pip stop / 50-pip target: -$3.63 / -$1.42 / +$3.51
  (LON) and -$2.02 / -$2.71 / -$7.80 (NY). Gold: -$3 to -$13 a trade (10 a year). Crypto NY looked good in 2017-22
  (+$8.55 a trade, t 2.0, 12 a year) but 2025-26 -$6.74. No costs ~0 for FX and gold.
- B. ADR exhaustion fade: a move of 1 x ADR keeps going more often than it snaps back. FX -$7.58 to -$8.66 a trade (620
  trades a year at 1 x ADR = -$80 to -$97 a week); crypto -$5 to -$13; gold about 0 (-$1.37 to +$1.63, t < 1). Even with
  no costs FX and crypto lose (-0.04R to -0.21R).
Status: FAILED (backtest). `results/round97/*.pkl` must not be committed.
