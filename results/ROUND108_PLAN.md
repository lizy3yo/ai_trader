# Round 108 plan (written 2026-12-20, before any result of this round): gold - sell at night, exit when invalidated, patterns

User: "check more in the gold like the selling part ... my peer turn 500-900 without losing by selling in the night and
closing on the next day ... no need for a concise 1:3 1:2 ... a strat that will go out once it is invalidated ... and more
pattern recognition". GOLD only. Known before: gold fell from ~$4,420 (30 Aug 2026) to ~$3,610 (22 Nov 2026).
Earlier: gold by session (2026-11-29) tested longs and a New York day short, not night sells held to the next day.

## Invalidation exit (no reward target anywhere)
The trade has a level that proves it wrong. Sell: the last confirmed swing high above price (3-bar fractal, known 3
bars later). When a lower swing high forms, the level moves down to it. Out at the next open after a CLOSE above the
level. Emergency stop 0.5 ATR(14) above the first level on the minute path (1R = entry to that stop). Buys mirror this.

## Part A - sell at night (1-hour bars)
"Night" depends on the time zone, so every entry hour is tested (New York 18:00 ... 16:00, 23 hours). One position at a time.
- Filters: F0 none; F1 downtrend (last close below the daily EMA20); F2 gold down over the last 24 h; F3 both.
- Exits: T next day (23 hourly bars later); V invalidation only (max 500 bars); TV whichever comes first.
Tries: 23 x 4 x 3 = 276.

## Part B - chart patterns (15m, 1h, 4h; sells and the mirrored buys counted apart)
Built from confirmed swings; entry at the next open after the close that breaks the line; within 30 bars of the last swing.
DT double top; TT triple top; HS head and shoulders; RECT rectangle; DTRI descending triangle; STRI symmetrical triangle;
WEDGE rising wedge; FLAG bear flag (pole >= 4 ATR, 20-60% pullback); SFP failed breakout (wick over the last swing
high, close back under).
- Exits: I1 invalidation level = the pattern's last swing; I2 = back through the broken line by 0.5 ATR. Both trail as above.
- Filters: W0 none; W1 with the daily EMA20 side.
Tries: 9 x 3 x 2 x 2 x 2 = 216. Total 492; about 11 would reach t >= 2 in BUILD by luck alone if costs were zero.

## Part C - the peer
What selling gold every night and closing the next day made by year and in Sep - Nov 2026, the share of months it made
money, and how often a 3-month window of it looks like a big win.

## Gate
Today's XM spread + 1.5 x check; swaps. $ = R x $33 (x 0.30 = the $500 x 2% account, 1R = $10). BUILD 2017-22: n >= 100,
avg > 0, t >= 2; CHECK 2023-24 > 0; EXAM 2025-26 > 0; > 0 at 1.5 x spread in all three; beats random entries (same
side, stop size and SAME exit rule, random bar within +-60 days) >= 90% in BUILD and in CHECK+EXAM; then it must add money
to the gold bot's rule. Tool: `tools/round108.py` -> `results/round108/results.txt`. Live bots are NOT touched.

## Result (2026-12-20, `results/round108/results.txt`, `peer.txt`): FAILED - 0 of 492 pass
$ = $10 risk a trade. Recent 1-hour pattern signals were read through first (`examples.txt`).
- **Night sells (276 tries):** none reaches BUILD t >= 2 (best +0.8); 3 are positive in all three periods. Next-day close
  -$0.63 / -$1.35 / -$0.10 a trade (B / C / E), win 36%. With the daily downtrend -$0.80 / -$1.89 / +$0.93: only 2025-26 pays.
- **Invalidation exit:** -$0.58 / -$0.75 / +$0.53 vs next-day close -$0.63 / -$1.35 / -$0.10. A slightly better exit, win
  27%, but it does not create an edge.
- **Patterns (216 tries):** none reaches BUILD t >= 2 (best 1h flat-side triangle sell, t 1.3, then -$2.59 in 2025-26).
  Pattern sells lose in 2017-24 almost everywhere. Best kind: inverse head and shoulders BUY, +$0.99 / +$0.66 / +$5.44, but
  its best single version has t 0.9 -> watch only.
- **The peer:** gold fell ~$800 from 30 Aug to 22 Nov 2026. Selling 0.01 lot (1 oz) every night with NO stop and closing 23 h
  later made +$583 to +$830 in Sep-Nov 2026 (win 52-65%, longest win streak 8-12, worst night -$108 to -$190). The
  same rule lost $2,678 to $3,409 from 2017 to Aug 2026 and $1,032 to $1,634 in 2025 alone. (What the peer really did is unknown;
  this is a replay of the description.)
Status: FAILED. No random control or exam was needed (no gate pass). Live bots untouched.
