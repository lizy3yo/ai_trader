# Round 84 plan (written 2026-12-03, before any result): fix the losing stretches

The user, after round 83 ("the strategies win only a little each trade, and sometimes they all lose together for
weeks"): "then do something about it". Two causes, two fixes. Own design, no questions. All passed streams at a fixed
$33 a trade (as round 81): income system 7 bots, crypto 30-minute second leg (BTC and ETH as two streams), gold
30-minute model (2017-22 cross-fitted as in round 83). Yardstick: DAYS LOST = worst drop / average $ a trading day
(how many days of average profit the worst losing stretch wipes out; lower is better). Now ~45 (2017-22) to ~80
(2025-26).

## A. Diagnosis (information)
The 5 worst losing stretches 2017-2026 (start, bottom, length, $ lost) and how much each stream lost in each; average
monthly correlation between streams in all months vs the worst 20% of months; system $ a day by how choppy the
markets were (average 20-day efficiency ratio of the streams' markets = |20-day move| / sum of daily moves, cut into
5 groups on 2017-22).
## B. Fixes (each chosen on 2017-22 only)
1. TREND GATE: a stream trades only when its own market's N-day efficiency ratio (yesterday's) is at or above that
   market's 2017-22 q-th percentile. N = 10 / 20 / 40 days, q = 20 / 40 / 60 (9 settings); pick the highest 2017-22
   $-a-day / |worst drop|.
2. DEAD WEIGHT OUT: drop every stream whose 2017-22 average is below +0.05R a trade or whose 2017-22 monthly t < 1.0.
3. BOTH (fix 2's streams with fix 1's chosen setting).
A fix WORKS if, against no fix, DAYS LOST is lower in BOTH 2023-24 and 2025-26 and $ a day is at least 80% of no fix
in both.
## C. Back to the $1,000 question
For no fix and each fix that works: the $ per trade at which the 2017-22 worst drop is $300 (fixed size, so the drop
scales with the size), and what that size makes a trading day in 2023-24 / 2025-26 with which worst drop.
Tool: `tools/round84.py` -> `results/round84/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-03, `results/round84/results.txt`): diagnosis done; 0 of 3 fixes work
With the gold model's 2017-22 trades cross-fitted, all streams at $33 make $14.1 / $13.9 / $13.4 a trading day;
worst drop -$974 / -$556 / -$1,077; days lost 69 / 40 / 80.
- The 5 worst stretches last 1-3 months (2026-04 to 07 -$1,077; 2018-05 to 06 -$974; 2018-08 to 11 -$973; 2025-10 to
  2026-01 -$795; 2017-07 -$705). The biggest losers in them are the US100 / US500 breakouts and the crypto legs.
- The streams do NOT move together: average monthly correlation +0.07 (worst 20% of months -0.06); in a bad month
  ~6 of 10 lose. The long stretches come from small edges per trade (US index breakouts +0.07 / +0.11R) adding up
  bad luck, not from one shared cause.
- By the day trades CLOSE, the system earns $1-2 a day in the choppiest 20% of days of 2023-26 and $37-40 in the
  most trending (this split partly sees the trades' own moves; round 85 checks it at entry).
- Several streams do BETTER when their own market is choppy (Keltner crypto, US index breakouts).
| Fix (chosen on 2017-22) | 2017-22 | 2023-24 | 2025-26 | Verdict |
|---|---|---|---|---|
| Trend gate (40-day efficiency >= 20th pct) | $11.7 a day, 69 days lost | $12.3, 46 | $8.9, 87 | no |
| Dead weight out (drops gold model, S&P dip-buyer) | $13.9, 61 | $12.1, 46 | $10.0, 116 | no |
| Both | $11.1, 62 | $9.8, 51 | $5.5, 137 | no |
- $1,000 question: a $300 worst drop in 2017-22 means $10.17 a trade -> about $4.1-4.4 a day in every period.
  $30 a day in 2023-26 needs $72 a trade -> 2023-26 worst drop -$2,366.
Status: FAILED (0 of 3 fixes). Market-wide trendiness at entry tested in round 85. Live bots NOT changed.
