# Round 132 plan (written 2026-12-24, before any result of this round): the 20/50 pullback only when the 20 line is respected

User, on the dashboard's example sell (gold 1h, 2026-11-11 18:00 Manila, sell 4,050.4): "we should not sell tho, the line isnt even respected as a zone because the previous candle body close pass it"; "not only in downtrend but in uptrend".
Checked first: 4 candles in a row closed above the 20 EMA before that sell. The old rule only forbids a body beyond the 50. (That trade won 5R; the new rule skips it.)

Base = round 130's rule P (4h 200 EMA trend, 20/50 crossover, pullback, engulfing candle closing beyond the last one, stop 1 ATR beyond the entry candle, gold 5R, crypto no target), buys and sells mirrored. "Closes past" = closes on the wrong side of the 20 EMA,
counted from the last candle whose whole body was on the right side, up to the candle before the signal.
- **NOW**: as it is. **ONE (main reading)**: at most one close past, the pullback candle itself, and the signal candle closes back on the right side. The user's own rule (body in the zone, not only the wick) needs that one candle.
- **ZERO (strictest reading)**: no close past the 20 at all; the pullback candle only touches it with its wick. **TWO, THREE**: up to 2 or 3 closes past, signal closes back. **SKIPPED**: the trades with 2 or more closes past (what the rule throws away).
Each also with a 2R target on all markets. 5m, 15m, 30m, 1h; gold, BTC, ETH; $33 a trade; 2017-22 / 2023-24 / 2025-26.
**Passes** if on 1h ONE (or ZERO) makes more a trade than NOW in all three periods and beats SKIPPED in all three, and a random pick of as many NOW trades does as well less than 5% of the time. Then the $100K exam. Otherwise: reported, dashboard untouched. Tool `tools/round132.py`.

## Result (2026-12-24, `results/round132/results.txt`, `look.txt`): does not pass on all three markets together; on gold 1h it clearly helped (WATCH)
- NOW equals round 130 (492 trades, $15,080). Hand check on the 18 saved gold examples: the user's trade had 4 closes past the 20 (skipped, it won 5R); 7 of the 18 are skipped (2 winners, 5 losers).
- **1h, all markets, $33:** NOW $91 / 213 / 147 a month ($25 / 52 / 27 a trade); ONE $23 / 37 / 19 ($14 / 26 / 8 a trade), worse than a random pick 86% of the time; ZERO $62 / -51 / 133. SKIPPED $33 / 51 / 31 a trade: on crypto the skipped trades hold the big winners. Worst drop NOW $2,043, ONE $1,331.
- **Gold 1h alone:** NOW 164 trades, $1,182, 21% wins, $7 a trade, drop $701, 13 losses in a row. ONE 71 trades, $1,972, 32% wins, $28 a trade, $17 / 9 / 24 a month, drop $235, 8 losses in a row, random pick as good 0%, without its best 5 trades still $1,138. SKIPPED $4 a trade.
  Caution: seen after the fact (one market of three, four chart sizes, two readings), 7 trades a year, 2020 is $1,108 of the $1,972. ONE also beat NOW a trade on gold 15m ($7 v $4) and 30m ($4 v -$3), not on 5m.
- **15m:** ZERO $229 / 83 / 51 a month, but without its best 5 trades -$1,683 and drop $5,054. 5m: ONE loses in 2025-26, drop $10,248. 30m: ONE $79 / 167 / 85, less than NOW in every period, luck 22%. With a 2R target nothing is worth trading on any size.
- No $100K exam run (did not pass). Dashboard untouched. Next is round 133.

**On the dashboard (2026-12-24, user: "can i see it in the app on how you trade the new one"):** first tab of the "Trade by hand" page, gold 1h only, five real trades (one is the user's screenshot, marked Skipped with the four closes numbered). Data `results/round132/page.py`, then `tools/dashboard_byhand.py`. At $750 a trade: $373 a month, worst drop $5,357;
$100K 2 Step passed 29 / 0% within 24 months, failed 0 / 0% (too few trades, not too much risk).
