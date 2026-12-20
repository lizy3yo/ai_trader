# Round 96 plan (written 2026-12-06, before any result of this round): Bitcoin's US clock since the spot ETFs

The user, after round 95: "cant you find something profitable then?" Own pick, no questions. A new, specific idea not
in the tested list: since the US spot Bitcoin ETFs started (11 Jan 2024), traders claim Bitcoin "dumps at 10 am New
York" and falls during US stock hours, then recovers outside them (ETF and US-desk flows trade on the US clock). Older
hour-of-day tests (rounds 4 / 6, tod files) pooled all years; a flow change in 2024 would be hidden there. This round
tests the claim only on the ETF era, with the years before as a control. Clock rules have no indicator to tune.

## Data, costs
BTCUSD (and ETHUSD as the check market; US spot ETH ETFs started 23 Jul 2024), XM minute data, New York clock.
ERA = 2024-01-11 -> 2026-11-27 (ETH: from 2024-07-23); CONTROL = 2017-2023 (shown, not a gate). Today's XM spread
(round 27 "today"), also 1.5 x spread and no costs. Shorts fill at the bid, exit at the ask; XM crypto swaps on
rollovers. Protective stop 0.5 x daily ATR(14) (known before the day) = 1R; $ = R x $33. Weekdays only.

## Versions (direction fixed by the claim; one trade a day each)
- U1 open dump: sell 09:30, out 10:30.
- U2 10 am dump: sell 10:00, out 11:00.
- U3 US morning: sell 09:30, out 12:00.
- U4 US session: sell 09:30, out 16:00.
- U5 outside US hours: buy 16:00, out next day 09:30 (Mon-Thu entries only, so no weekend hold).

## Works if (BTCUSD, per version; 5 tries)
ERA: n >= 300, average R > 0 with t >= 2; each of 2024 / 2025 / 2026 > 0; > 0 at 1.5 x spread; clock check: the
same side and holding time started at each of the 48 half-hours of the day (ERA) - the version must be in the best 10%
(rank 1-5 of 48); and ETHUSD, the same rule unchanged over its ETF era, > 0. Verdict "works (backtest)" only if all hold.

## Reported
Per version and market: trades, win %, average R, t, $ a trade, $ a month, ERA years, CONTROL, no costs, 1.5 x spread,
clock rank. Plus the plain average BTC move ($ and %) per half-hour of the New York day, ERA vs CONTROL.

Tool: `tools/round96.py` -> `results/round96/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-06, `results/round96/results.txt`): FAILED - no "10 am dump"; Bitcoin's US-hours moves are a coin flip
- BTCUSD, ETF era (751 weekdays, today's spread $50 = 0.066% of price): **0 of 5 pass**. Sell 09:30-10:30 -$0.58 a trade
  (t -0.9); sell 10:00-11:00 ("10 am dump") -$0.96 a trade (t -1.6; no costs +0.010R = nothing); sell 09:30-12:00 -$0.13;
  sell the whole US session $0.00; buy 16:00 -> next 09:30 -$0.05 (2024 +0.12R, 2026 -0.15R). Years flip sign; at 1.5 x
  spread every version loses. CONTROL 2017-23 is the same (~0).
- ETHUSD (ETF era from Jul 2024): all 5 lose (-$0.64 to -$2.29 a trade; spread 0.22% of price).
- Half-hour table: the only ETF-era clock pattern on both coins is a small bounce right after 16:00 New York (BTC
  +0.042% t 2.9 = ~$32 a coin; ETH +0.059% t 3.0) and 17:30 (BTC +0.051% t 4.0) - found by looking (48 slots), absent
  2017-23, and smaller than one spread (0.066% / 0.22%), so not tradeable at XM costs. Watch only.
Status: FAILED (backtest).
