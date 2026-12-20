# Round 86 plan (written 2026-12-03, before any result): one model that learns which trades of ALL streams tend to lose

The user, after rounds 84-85 ("do more"): the strategies win too little per trade and the losing stretches are too long.
The search for new simple rules on gold / FX / BTC / ETH is nearly exhausted (rules on 51 altcoins and other metals were
already ruled out in `results/replication.txt`). Rounds 84-85 tried hand-made filters (each market's or all markets'
trendiness): no good. This round tries the general version: ONE learning model on the pooled trades of all 10 passed
streams (about 3,000 trades in 2017-22) that predicts each trade's result from what is known when it opens, then skips
or halves the trades it expects to lose. Pooling gives the model ~10x more examples than one stream alone (the
per-stream models of rounds 80 / 82 had too few). Own design, no questions. Same streams and yardstick as round 84 ($33
a trade; days lost = worst drop / average $ a trading day).

## Inputs (known when the trade opens; daily values are YESTERDAY's)
Stream (category); entry hour; weekday. For the stream's own market (gold, US500, US100, Japan 225, BTC, ETH; daily
bars): 5-day / 60-day ATR ratio; 10-, 20-, 40-day efficiency ratio; 20- and 60-day move in ATRs; distance from the 50-
and 200-day averages in ATRs; place in the 20-day range (0-1); yesterday's range and move in ATRs. Across all six
markets: average 20-day efficiency and average 5/60 ATR ratio; BTC, gold and US500 20-day moves in ATRs. Recent
results: the stream's last 5 and last 20 CLOSED trades (sum of R) and all streams' closed R in the last 10 and 30 days.
## Model and choice (2017-22 only)
Gradient-boosted trees (sklearn HistGradientBoostingRegressor, 15 leaves, 100 per leaf, rate 0.05, 150 rounds, seed
86), target = the trade's R clipped to [-1.5, +4]. 2017-22 scores are cross-fitted (3 folds: 2017-18 / 2019-20 / 2021-22,
each scored by a model trained on the other four years). Variants: SKIP or HALF-SIZE the trades in the bottom 10 / 20 /
33 / 50% of scores (8 variants; cut = that quantile of the cross-fitted 2017-22 scores). Chosen: highest 2017-22
$ a day / |worst drop|. 2023-24 and 2025-26 are scored by ONE model trained on all of 2017-22 (never refitted), same cut.
## Works if (all three)
1. Days lost lower than no change in BOTH 2023-24 and 2025-26.
2. $ a day at least 80% of no change in both.
3. Beats random: skipping (or halving) the same number of trades at random, 1,000 times per period, the model's days
   lost is lower than at least 90% of the random draws in BOTH 2023-24 and 2025-26.
Shown first (information): average R of the kept vs the cut trades in each period, and the inputs the model leans on
(permutation importance on 2017-22 cross-fitted scores).
Then the $1,000 question as round 84 (size for a $300 worst drop in 2017-22; size for $30 a day in 2023-26).
Tool: `tools/round86.py` -> `results/round86/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-03, `results/round86/results.txt`): does not work - the model has no skill on unseen years
- 6,286 trades (3,605 entered 2017-22), 23 inputs. Rank correlation of the model's score with the trade's result:
  2017-22 (cross-fitted) +0.039, 2023-24 +0.006, 2025-26 -0.010 (0 = no skill). Per stream 2023-26: -0.09 to +0.12,
  mostly negative. Inputs it leaned on: the stream itself, 40-day trendiness, place in the 20-day range, recent results.
- Chosen on 2017-22: HALF size for the bottom 50% of scores: kept trades +0.23 / +0.23 / +0.22R vs halved +0.13 /
  +0.12 / +0.09R; $11.6 / $11.2 / $11.8 a day, days lost 67 / 39 / 68 (no change 69 / 40 / 80). Tests 1-2 pass, but
  halving the SAME number of trades at random does as well: the model beats random only 80% (2023-24) / 93% (2025-26)
  -> does not work. SKIP versions lose more money than they save.
- $1,000: still ~$4.3-4.6 a day at a $300 worst drop; $30 a day needs a ~-$2,100 drop.
Status: FAILED. Live bots NOT changed.
