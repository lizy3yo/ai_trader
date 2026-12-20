# Round 23 plan (written 2026-11-30, before any result)

Own designs, no questions. Round 22 (short-side trend) failed. Three new ideas, none in TESTED_FAMILIES:

## A. Volatility-expansion long ("inverse leverage effect")
Unlike stocks, gold's volatility RISES when gold rises (safe-haven demand shocks; Baur 2012), and crypto shows the same in
bull phases. A jump in short-term volatility while price is up flags a demand shock that may persist for days.
Daily bars built from 1-hour (gold, NY 17:00 day) / 4-hour (crypto, server day) XM bars; signal at the day's close, buy at the
next day's first bar open; stop 3 x daily ATR(14); R = profit / stop distance; XM spread floor and long swaps.
rv5 / rv60 = standard deviation of daily log returns over the last 5 / 60 days.
- A1 gold: rv5 > 1.3 x rv60 AND close > close 5 days ago -> hold 5 days (sell at the open of day 6).
- A2 gold: same entry -> sell at the next open after a day with rv5 < rv60, or after 20 days.
- A3 BTC + ETH: the A1 rule.
Pass: BUILD 2017-22 >= 40 trades, average >= +0.20R, monthly t >= 2.0, AND the average beats >= 95% of 200 random-entry
draws (same number of trades, same hold and stop, random days); CHECK 2023-24 average > 0; EXAM 2025-26 average > 0 and
$/month > 0.

## B. Friday weekend-squaring fade (7 FX majors + gold, 1-minute bars)
Dealers and funds cut risk before the weekend, so a large week-to-date move partly retraces on Friday afternoon.
Week move = Monday 00:00 -> Friday 12:00 New York. If |move| > k x its standard deviation over the previous 52 weeks, fade it
from Friday 12:00 to 16:50 NY. Stop 2 x sigma, where sigma = standard deviation of the 12:00-16:50 Friday move over the
previous 52 weeks; R = profit / sigma. B1: k = 1.0. B2: k = 0 (every Friday).

## C. London lunch reversal (7 FX majors + gold, 1-minute bars)
The London morning (08:00-12:00 London) carries the day's European order flow; desks square up over lunch before New York
data (13:30 London). If the morning move > k x its standard deviation over the previous 60 days, fade it from 12:00 to 13:25
London. Stop 2 x sigma (sigma of the 12:00-13:25 move, previous 60 days); R = profit / sigma. C1: k = 1.0. C2: k = 0.

Pass for B and C (standard gates, pooled over the 8 markets): BUILD >= 250 trades, average >= +0.05R, per-day t >= 3,
>= 4 of 6 years up; CHECK >= +0.03R, t >= 1.5; EXAM > +0.03R, t >= 2, >= half the months up.
Lot check at $1,650 for any pass. Tool: `tools/round23.py` -> `results/round23/results.txt`.

## Result (2026-11-30, `results/round23/results.txt`): 0 of 7 pass
- A1 / A2 gold volatility expansion: -0.01R in 2017-22 (47 / 44 trades), beats only 72-75% of random entries.
- A3 BTC + ETH: 98 trades +0.16R, monthly t 1.99, beats 94% of random entries (gate +0.20R, t 2, 95%) -> near miss, fail;
  2023-24 +0.11R. Not re-tuned (would be data mining).
- B Friday weekend-squaring fade: B1 -0.25R, B2 (every Friday) -0.23R, every market and year negative.
- C London lunch reversal: C1 -0.25R, C2 -0.21R, every market negative. On XM spreads these 1-5 hour FX windows cost
  ~0.15-0.2R a trade and there is no reversal edge to pay for it.
