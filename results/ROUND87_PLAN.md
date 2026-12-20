# Round 87 plan (written 2026-12-03, before any result): give each stream its own size (risk budgeting)

Rounds 81-86 traded every passed stream at the same $33 a trade. Professional multi-strategy desks do not: they give
more risk to the streams that earn more per unit of swing and less to the weak ones. With uncorrelated streams (round
84: +0.07) the best split is size proportional to edge / variance. Round 10 tried inverse-volatility on only 3 bots
(failed); round 84 tried a crude 0 / 1 cut (dead weight out, failed). This round tests proper weights on all 10 streams.
Own design, no questions. Streams and yardstick as round 84; days lost = worst drop / $ a day (it does not depend on the
overall size, so it measures the split itself).

## Weights (from each stream's 2017-22 daily $ at $33 a trade; scaled so the average weight is 1; each capped at 3)
- W1 EDGE / VARIANCE: w = shrunk mean / variance, shrunk mean = mean x max(0, 1 - 1/t^2) (t = the mean's t-stat).
- W2 MEAN-VARIANCE: w = inverse(covariance shrunk 50% toward its diagonal) x shrunk mean, negatives set to 0.
- W3 EQUAL SWING: w = 1 / daily $ standard deviation (every stream swings the account the same).
- W4 T-STAT THIRDS: weight 0.5 / 1 / 1.5 for the bottom / middle / top third of streams by 2017-22 t-stat.
Chosen: highest 2017-22 $ a day / |worst drop|.
## Works if (all three)
1. Days lost lower than equal weights in BOTH 2023-24 and 2025-26.
2. $ a day at least 80% of equal weights in both.
3. Beats random splits: 1,000 random weight sets (Dirichlet, average 1, cap 3); the chosen weights' days lost is lower
   than at least 90% of them in BOTH 2023-24 and 2025-26.
Shown first: each stream's 2017-22 / 2023-24 / 2025-26 $ a day, t-stat and the four weight sets.
Then the $1,000 question as round 84. Tool: `tools/round87.py` -> `results/round87/results.txt`. Live bots NOT touched.

## Result (2026-12-03, `results/round87/results.txt`): does not work - equal sizes stay best
- 2017-22 t-stats: crypto legs / Keltner / US100 3.1-3.3, gold trend 2.2, US500 2.0, Japan 225 1.8, S&P dip-buyer 0.9,
  gold 30-min model 0.2 (cross-fitted). The weights follow this, but the order changes later (gold model is the BEST
  stream in 2025-26 at $3.08 a day; Crypto leg ETH loses in 2023-24).
- Chosen on 2017-22: W1 edge / variance (2017-22 days lost 50 vs 69): 2023-24 49 vs 40, 2025-26 108 vs 80; $ a day
  $11.5 / $9.8 vs $13.9 / $13.4; beats random splits only 64% / 29% -> does not work. W2 the same; W3 (equal swing) cuts
  2025-26 days lost to 49 but halves the money and is worse in 2023-24; W4 worse in 2025-26.
- Equal weights beat the median random split (random median days lost 56 / 93 vs equal 40 / 80).
- $1,000: equal weights ~$4.1-4.4 a day at a $300 worst drop; W1 ~$4.4-6.0 but its later drops are larger.
Status: FAILED. Live bots NOT changed.
