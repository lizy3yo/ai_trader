# Round 20 plan (written 2026-11-30, before any result)

Non-stop search, no questions (user). Pyramiding (adding to winners) on the crypto Keltner bots - the one trade-management
idea not yet tried on them (round 11 tried entries / exits; pyramiding was only tried on the US-index breakout).
Trend edges earn from a few big runs, so adding size inside a run that is already working may raise dollars per drawdown.

Base (re-simulated): XM BTCUSD / ETHUSD 4-hour bars, EMA(24) middle, bands +- 2 x ATR(24) (Wilder); buy at the next open
after the first close above the upper band; exit at the next open after a close below the middle line; backup stop
3 x ATR(24) from the entry. XM spread floor, longs buy the ask, stop first, XM swaps every night (scaled by price).
Each unit risks $33 (R = profit / that unit's 3-ATR stop distance).
- P1: one add-on unit when a close is >= entry + 2 x ATR(entry); the add-on enters at the next open with its own 3-ATR
  stop and leaves with the base trade (middle-line exit) or at its own stop.
- P2: up to two add-ons, at +2 and +4 x ATR(entry).
- P3: one add-on at the first NEW close above the upper band after the trade is +1 x ATR in profit (a second breakout).
Pass (portfolio BTC + ETH): more dollars a month at equal worst drawdown AND a higher monthly Sharpe than the base in
BUILD 2017-22 AND CHECK 2023-24; EXAM 2025-26 must agree on dollars a month. Base is also checked against the bot backtest.
Lot check at $1,650 for any pass (two units at once must both fit the minimum lot).
Tool: `tools/round20.py` -> `results/round20/results.txt`.

## Result (2026-11-30, `results/round20/results.txt`): FAILED the pre-registered gate, 0 pass (but close)
- Sanity: the re-simulated base matches the bot backtests ($82.9 vs $84.3 a month in BUILD, $75.1 vs $78.5 CHECK,
  $17.2 vs $17.4 EXAM; same Sharpe and drawdown).
- P1 one add-on at +2 ATR: at the base's worst drawdown $101.9 vs $82.9 a month (BUILD) and $92.0 vs $75.1 (CHECK);
  raw $138.8 / $129.0 a month with deeper drops (-$378 / -$474). Sharpe 1.27 vs 1.35 in BUILD -> fails the Sharpe part;
  CHECK better on both. Add-on units alone: +1.10R (111) and +0.89R (44).
- P2 add-ons at +2 and +4 ATR: more money at equal drawdown in both periods ($95.3, $106.1), Sharpe lower (1.18 / 1.30).
- P3 add-on at a second breakout: add-ons +0.55R; at equal drawdown $84.1 (BUILD) vs $82.9, Sharpe lower -> fail.
- Follow-up: round 21 A tests P1 / P2 on 2025-26 only (pyramiding has not been looked at there).
