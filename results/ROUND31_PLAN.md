# Round 31 plan (written 2026-12-01, before any result): four new ways to predict the big move

The user: "test better ways to predict the big move, explore more". Round 30 showed a tree model on 37 price features is
a coin toss on unseen years. This round tries four other kinds of predictor that have not been tested here, plus their
average. Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, NY time).
Same task, data and trading rules as round 30 (k = 1 daily range only): at every hour close, which comes first,
price up 1 ATR or down 1 ATR? Learn 2017-22 -> test 2023-24; re-learn 2017-24 -> test 2025-26 (training rows must be
decided before the test period).

## The predictors of DIRECTION
1. **Chart-shape matching ("has this chart happened before?")**: the shape of the last 48 hourly closes and the last 10
   daily closes (each vs the current price, in ATR). Find the 200 most similar moments in the same market's training
   years (every 2nd hour) and use how often price went up first after them.
2. **Neural network on raw bars ("AI reads the chart")**: scikit-learn MLPClassifier (layers 64 and 32, alpha 0.001,
   batch 512, up to 30 passes, early stopping on 10% of training rows, seed 31) on the last 48 hourly returns, ranges and
   volumes (each scaled by ATR or its 20-day average) plus the hour; one per group.
3. **Whole-market model ("what are the other markets doing?")**: round 30's 37 features plus every one of the 10 markets'
   moves over 1h / 4h / 24h / 5 days (in their own ATR), a US-dollar basket from the 7 majors over the same windows, and
   this market's rank among the 10 over 24h and 5 days. Same gradient-boosted trees as round 30.
4. **Average of 1, 2, 3 and the round 30 model.**
Each is traded with round 30's three rules at k = 1 (1R = 1 ATR): BET (p >= 0.55 buy / <= 0.45 sell, exit at +-1 ATR),
ALWAYS-IN stop and reverse (0.52 / 0.48), CONFIDENT (enter 0.55 / 0.45, exit when p crosses 0.50) -> 4 x 3 x 3 groups = 36.

## The predictor of TIMING ("when does a big move come?", direction left to price)
5. Label: price moves 1 ATR (either way) within 8 hours. Same trees, whole-market features (3). In the hours the model
   ranks in its top tenth (cut-off = 90th percentile of its predictions on its own training years): a straddle - buy stop
   0.25 ATR above and sell stop 0.25 ATR below the hourly close, valid 2 hours (first fill cancels the other; skip if both
   trigger in the same minute); stop one spread beyond the other order; target 1 ATR from the fill (about 2R); 24-hour
   limit. One trade at a time. 3 groups -> 3 candidates. 39 candidates in all.

Costs and fills as round 30 (today's XM spread, swaps per night, stop wins ties; stop entries fill when the bid crosses,
longs pay the ask). $ = R x $33.

## Pass (each candidate) - same as round 30
1. 2023-24: >= 50 trades, average >= +0.05R, monthly t >= 2.0, more than half of the group's markets positive, beats >= 95%
   of 200 random-timing draws (same market, same side, random day within +-60 days at the same clock time, same exits;
   straddle: the same straddle on a random day), > 0 at 1.5 x today's spread.
2. 2025-26: average > 0, $/month > 0, > 0 at 1.5 x spread.
Shown: % right / AUC of every predictor on the unseen years; for 5, how often a fast 1-ATR move follows its top-tenth
hours vs all hours. Lot-size check for any pass. Tool: `tools/round31.py` -> `results/round31/results.txt`.

## Result (2026-12-01, `results/round31/results.txt`, `results/round31/gold_drift_check.txt`): 1 of 39 passes the gate - weak
Checks: the straddle re-done by a slow minute loop (120 / 120 match), chart-shape matching by brute force (10 / 10),
shape inputs by hand.

**DIRECTION is still a coin toss on unseen years with every new predictor:** right 49-51% (FX), 49-52% (crypto), 53-58%
(gold - less than "always say up", since gold went up first in 56-60% of those hours). Chart matching, the neural net,
the whole-market model and the average all look smart on their training years (59-75% right) and not after.

**TIMING is predictable:** in the hours the model flags (top tenth), a fast 1-ATR move within 8 hours follows 18-23% of
the time vs 4-7% normally (3-5x, AUC 0.73-0.82 on unseen years). But the straddle that trades it loses or makes ~0
(FX -0.06 / -0.11R, gold -0.01 / +0.07R, crypto -0.01 / -0.01R): knowing a big move is coming without knowing its
direction does not pay - price often triggers one side, then runs the other way.

**The one pass: GOLD, neural net, 1:1 bet (+-1 ATR)**
| Period | Trades | Win | Avg | $/month at $33 | t | Worst drop | Simply buying gold (same bracket, one at a time) |
|---|---|---|---|---|---|---|---|
| 2023-24 (unseen) | 216 (166 buys) | 61% | +0.19R | $55 | 2.99 | -$251 | +0.07R, $21/month |
| 2025-26 (unseen) | 229 (191 buys) | 55% | +0.08R | $25 | 1.08 | -$701 | +0.09R, $31/month |
- Beats random timing 96% / 80%; 1.5x spread +0.16R / +0.08R; old spreads +0.17R. Its sells made +0.21R in 2023-24 (random
  sells -0.19R) but -0.05R in 2025-26.
- Weak: 1 pass in 39 is about what luck gives; in 2025-26 it did no better than always buying gold; it is mostly long
  in a gold rally. Lot check: gold's daily range grew so much that the smallest position (0.01 lot) with a 1-ATR stop
  risks ~$81 (max $283) in 2025-26 -> at $33 a trade 76% of trades cannot be placed on the $1,650 account.
- Status: PASS of the pre-registered gate, not a real edge over buying gold -> watch only. No bot written, live bots
  NOT changed.
