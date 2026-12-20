# Round 38 plan (written 2026-12-01, before any result): ETH vs BTC "rubber band" (pair snap-back)

ETH and BTC move together most of the time. When ETH gets unusually far ahead of (or behind) BTC, trade the gap closing:
sell ETH and buy BTC (or the reverse), sized so that the BTC leg hedges ETH's normal BTC exposure. Earlier rounds tested
the ETH/BTC ratio as a TREND switch (failed), never the snap-back. Own design, no questions. XM minute data, NY time.

## Rule (decided at hour closes)
- Spread s = log(ETH) - beta x log(BTC); beta = slope of ETH's hourly returns on BTC's over the lookback (earlier hours
  only); z = (s - its lookback average) / its lookback standard deviation.
- Enter when z >= +Z (sell ETH, buy beta x as many dollars of BTC) or z <= -Z (the reverse), at the next minute's open
  (buys at the ask, sells at the bid). Exit at the next minute's open after the hour close where z is back to 0 (crossed),
  or z reaches +-4 (stop), or after 10 days. Swaps on both legs per night (XM, price-scaled).
- 1R = the money lost if the spread moves 2 standard deviations against the trade (z from +-2 to +-4 at entry size);
  $ = R x $33.
- Versions: Z = 2.0 or 2.5; lookback = 10 days (240 hours) or 30 days (720 hours) -> 4 candidates.

## Pass (each candidate)
1. BUILD 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, beats >= 95% of 200
   random-timing draws (each trade copied 20 times on a random day within +-60 days at the same clock time, same side,
   held as long, same size rule).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Lot-size check for any pass (two legs). Tool: `tools/round38.py` -> `results/round38/results.txt`.

## Result (2026-12-01, `results/round38/results.txt`): 0 of 4 pass - the snap-back loses strongly
Every version loses in all three periods: 10-day lookback -0.61 / -0.48 / -0.31R a trade (Z 2; t -5.8 / -4.3 / -3.3),
-$64 to -$91 a month; 30-day lookback -0.25 / -0.09 / -0.17R. It does much WORSE than random timing (random copies -0.27R;
beats random 0-13%): when ETH breaks away from BTC by 2+ standard deviations, the gap tends to keep growing, not close.
Status: FAILED. Note for round 39: the mirror image (follow the divergence) is a hypothesis formed AFTER seeing these
results on all periods - it cannot be a clean test.
