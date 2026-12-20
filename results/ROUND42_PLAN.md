# Round 42 plan (written 2026-12-01, before any result): opening-range breakout at the UTC day open (00:00 UTC)

Crypto's "daily candle" on most exchanges opens at 00:00 UTC (19:00 or 20:00 New York); the Asian trading day starts
around the same time for gold and FX. Opening-range breakouts were tested at the London open (gold), the New York open
(indices), the Monday range and the Europe / Asia opens on US indices - not at 00:00 UTC on crypto, gold or the FX majors.
Own design, no questions. Markets: GOLD, 7 FX majors, BTCUSD, ETHUSD (XM minute data).

## Rule
- Opening range = high and low of the first W minutes after 00:00 UTC (W = 60 or 120).
- Afterwards, until 23:59 UTC: the first minute whose bid high goes above the range high -> buy (fill at the range high
  or the open if it gapped, plus the spread); first below the range low -> sell. Only the first breakout of the day;
  skip the day if both happen in the same minute.
- Stop: the other side of the range (one spread beyond). Skip if the stop is under 3 spreads.
- Exits: **EOD** = at the day's last minute (23:59 UTC); **2R** = target 2 x the range, else at the day's end.
- 1R = the distance to the stop; $ = R x $33. Today's XM costs, swaps if held over 17:00 NY, stop wins ties.
Candidates: 2 range lengths x 2 exits x 3 groups (FX, GOLD, CRYPTO) = 12.

## Pass (each candidate)
1. BUILD 2017-22: >= 100 trades, average >= +0.05R, monthly t >= 2.0, >= 4 of 6 years up, more than half of the group's
   markets positive, beats >= 95% of 200 random-timing draws (same market, same side, same stop and target in ATR, same
   holding time, random day within +-60 days at the same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Lot-size check for any pass. Tool: `tools/round42.py` -> `results/round42/results.txt`.

## Result (2026-12-01, `results/round42/results.txt`): 0 of 12 pass
- Crypto (exit at the day's end) passes step 1: 60-minute range +0.15R, $206/month, t 3.06; 120-minute +0.12R, $169/month,
  t 3.32 (2017-22, beats random 100%) - then loses: 2023-24 -0.10 / -0.08R (t -2.2 / -2.6), 2025-26 -0.15 / -0.05R
  (-$294 / -$107 a month). Crypto's intraday momentum of 2017-22 has turned into mean reversion since 2023 (same pattern
  as crypto turn-of-month in round 41, the panic bounces in round 40 and ETH/BTC in round 39).
- FX loses heavily in every version (-0.07 to -0.18R, -$350 to -$710 a month at $33 per trade on 7 markets).
- Gold ~0 in 2017-22 and 2023-24, +0.13 to +0.22R in 2025-26 (gold rally).
Status: FAILED. No bot written, live bots NOT changed.
