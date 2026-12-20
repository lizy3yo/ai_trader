# Round 92 plan (written 2026-12-04, before any result of this round): scalping - which reward-to-risk is better?

The user: "can we have strategy in scalping wherein its 1:1, but the winrate is good or 1:1.5 or more / lets see whats
rrr is better". Earlier rounds (scalp search rounds 1-4, scalp deep dive, round 68) found no scalping edge on XM: the
spread eats it. This round asks the user's exact question: on the SAME scalping entries, does a 1:1 target (high win
rate) or a 1:1.5 / 1:2 / 1:3 target (lower win rate, bigger wins) do better after costs? Own design, no questions.

## Markets, bars, periods, costs
GOLD, 7 FX majors, BTCUSD, ETHUSD (XM minute data, New York clock). Bars: 1, 5 and 15 minutes. Periods: BUILD 2017-22,
CHECK 2023-24, EXAM 2025-26. Costs: today's XM spreads (round 27 "today"); also shown with no costs (to see the entry's
raw edge) and at 1.5 x spread. Long fills at the ask, exits at the bid (shorts the mirror). Swaps on rollovers.

## Entries (signal on a bar close, entry at the next minute's open; no signal on bars starting 16:00-18:59 New York;
## after a signal the same entry waits 12 bars on that market)
- E1 trend pullback: EMA20 > EMA50, the bar's low touched EMA20 and it closed above EMA20 and up (mirror for sells).
- E2 breakout: close above the highest high of the 20 bars before, and above EMA50 (mirror).
- E3 fade: close below the lower Bollinger band (20, 2) and RSI(14) < 30 -> buy (mirror).
- E4 session open breakout: the first 15 minutes of London (03:00 NY) and New York (08:00 NY); the first bar close
  beyond that range in the next 2 hours -> trade the break (one per session).
- E0 random: as many trades as E1, random bar closes and random side (the cost-only baseline).
## Exits (the question)
Stop = 1.0 x ATR(14) of the bar size (info: 0.5 x and 2 x). Target = RRR x stop with RRR 0.5 / 1 / 1.5 / 2 / 3.
Time stop 48 bars, then out at the market. Stop and target in the same minute -> the stop (conservative).

## Reported
A. For each RRR (pooled, per bar size and per market group): win rate, break-even win rate, average R with costs and
   with no costs, $ a trade and $ a trading day at $33 a trade ($1,650 at 2%).
B. Each entry x bar size x RRR, per group: average R in BUILD / CHECK / EXAM, no-cost BUILD, 1.5 x spread BUILD.
## Works if (per entry x bar size x RRR x market or group, stop 1 ATR; chosen on BUILD only)
BUILD average R > 0 with t >= 2 and >= 300 trades; CHECK > 0; EXAM > 0; 1.5 x spread > 0 in all three; then beats
random timing (same side, same stop in ATR, same clock time, random day +-60 days; 200 draws) in >= 90% in BUILD and
in CHECK + EXAM. Verdict "works (backtest)" only if all hold.
## The RRR answer (whatever the verdict)
Which RRR has the best average R and $ a day, with costs and without, per bar size; and how much the cost per trade
(spread / stop) decides it.

Tool: `tools/round92.py` -> `results/round92/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-04, `results/round92/results.txt`): no RRR makes scalping pay on XM; the spread decides, not the RRR
- Gate: 780 tries (10 markets + 3 groups x 3 bar sizes x E1-E4 x 5 RRRs), **0 pass BUILD** (none even > 0 after costs),
  so the random-timing check (E) had nothing to test. Every entry, bar size and RRR loses after today's costs.
- RRR barely matters. Same entries, 1:0.5 -> 1:3: the win rate falls exactly as much as the win grows. Gold 5-minute
  (E1-E4): 1:0.5 win 51% (need 65%), 1:1 39% (need 50%), 1:1.5 31% (40%), 1:2 26% (34%), 1:3 21% (26%) -> all about
  -0.21R a trade (-$7 at $33). Gold 15-minute: 1:1 win 43% (need 50%), all RRRs -0.12 to -0.13R (-$4 a trade).
- With NO costs every RRR is about 0 (-0.02 to +0.05R), the same as random entries: the entries have no real edge, so
  the result is just minus the cost. Only E3 fade on 1-minute bars shows a raw +0.05 to +0.14R, but its cost there is
  50-240% of the stop.
- What decides it is cost as a share of the stop (stop = 1 ATR of the bar): gold 1m 54%, 5m 21%, 15m 11%; FX 1m 215%
  (the spread is bigger than the stop), 5m 81%, 15m 43%; crypto 1m 237%, 5m 82%, 15m 44%. Section C: gold 5-minute
  with a 0.5 / 1 / 2 ATR stop loses -0.40 / -0.21 / -0.11R: the loss halves when the cost share halves.
- Answer to the user: with a fixed stop, 1:1 (high win rate) and 1:2 / 1:3 (low win rate) end the same; a slightly
  bigger target is a hair better (-0.505R vs -0.521R on gold 1m) because the spread is paid once either way. A
  "good win rate at 1:1" does not exist here without an edge; our working bots trade 30m-4h+ where costs are a few % of
  the stop.
Status: FAILED (backtest). Scalping at XM spreads stays dead at every RRR; `results/round92/*.pkl` must not be committed.
