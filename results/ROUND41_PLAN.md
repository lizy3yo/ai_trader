# Round 41 plan (written 2026-12-01, before any result): turn of the month on gold and crypto

New money tends to arrive around the turn of the month (salaries, fund and ETF inflows, savings plans). The effect was
tested here on the S&P 500 (hunt) and on FX month-end flows (round 14), never on gold, BTC or ETH. Own design.
Markets: GOLD, BTCUSD, ETHUSD (XM minute data; days = 17:00-New-York days; months by the day's label).

## Rule (long only)
- **TOM5**: buy at the start of the second-to-last trading day of the month, sell at the end of the 3rd trading day of
  the new month (5 days).
- **TOM3**: buy at the start of the last trading day, sell at the end of the 2nd trading day (3 days).
Buy at the ask, sell at the bid, swaps per night. No stop. 1R = one daily ATR at entry (so $33 per daily range).
Candidates: 2 windows x 2 groups (GOLD, CRYPTO = BTC + ETH pooled) = 4.

## Pass (each candidate)
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both crypto markets positive,
   beats >= 95% of 200 random-timing draws (same market, same holding length, random start within +-60 days at the
   same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round41.py` -> `results/round41/results.txt`.

## Result (2026-12-01, `results/round41/results.txt`): 0 of 4 pass
- Crypto TOM5 passes step 1 (2017-22: 144 trades, +0.72 ATR a trade, $48/month, t 2.97, beats random 100%) and then turns
  negative: 2023-24 -0.40 ($-26/month), 2025-26 -0.07. TOM3 the same pattern. The crypto turn-of-month effect did not survive.
- Gold is positive in every period but weak: TOM3 +0.27 / +0.04 / +0.38 ATR ($9 / $1 / $11 a month; 2017-22 t 1.78);
  TOM5 +0.06 / +0.17 / +0.68 (t 0.30). Watch only (too small to matter at $33).
Status: FAILED. No bot written, live bots NOT changed.
