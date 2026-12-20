# Round 29 plan (written 2026-12-01, before any result): can we PREDICT the big moves? (small stop, huge target)

The user's idea: big moves can be predicted, so trade them with a small stop and a huge take-profit. Own design, no
questions. Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, NY time).

## The question, made exact
A "big clean move" for a trade = price runs T times the stop in our favour BEFORE it touches the stop (T = 10, 20, 30),
within 10 days. With a stop one-tenth of a day's range, 10R = one full day's range in our direction without first going
one-tenth against us. If price moved like a coin toss, this happens 1 time in T+1 (10R: 9.1%, 20R: 4.8%, 30R: 3.2%),
whatever the volatility - so knowing only WHEN a big move comes does not help a tiny stop (the wiggle before the move
hits it). A prediction is useful only if it raises that hit rate - knowing the direction and that price will not
wiggle back first - by more than the costs (spread = 5-56% of such a stop, plus overnight swaps).

## Data: every hour, both directions
Decision at every hour close (minute :59), entry at the next minute's open (buy at the ask / sell at the bid), both
sides, two stop sizes: S1 = 0.10 x daily ATR, S2 = 0.25 x daily ATR (ATR = 14-day average range of completed 17:00-NY
days), fixed distance from the fill. Exits per row: 10R, 20R, 30R targets and a runner (trail 5R behind once +5R),
10-day time limit, stop wins ties, swaps per night (price-scaled), today's XM spread (`tools/round27.py` "today").
Same trade engine as round 28 (`round28.Mkt.sim`, checked 40/40 against a brute-force version).

## Predictors (fixed list, all known at the decision minute; "signed" = flipped for shorts so + means our direction)
time: hour of day (NY), day of week, minutes to the next scheduled US release today (jobs, CPI, Fed; `data/news_events.csv`)
quiet / busy: range of the last 1h, 4h, 24h and today so far / ATR; yesterday's range / ATR; 5-day / 50-day ATR;
tick volume of the last hour / its 20-day average for that hour; spread / stop
move so far (signed): return of the last 1h, 4h, 24h, 5 days, 20 days / ATR
location (signed): distance to the 20-day and 55-day high (low for shorts) / ATR; close vs daily EMA(50) / ATR;
position in today's range; position in the last-24h range
market name (FX and crypto groups pool several markets).

## Part 1 (description only, no pass/fail): which single predictors raise the hit rate?
For S1 / 10R, per group (FX, GOLD, CRYPTO): hit rate of all hours vs the coin-toss 9.1%; then for each predictor the
hit rate in its top and bottom fifth (cut points from 2017-22), in 2017-22 and again in 2023-24.

## Part 2 (the test): a model that scores every hour, then trades only the best hours
- Model: gradient-boosted trees (scikit-learn HistGradientBoostingClassifier, fixed settings: depth 3, 200 rounds,
  learning rate 0.05, min 1,000 rows per leaf, no tuning), one per group x stop size x target (10R / 20R / 30R),
  label = target reached before the stop.
- Walk-forward: model trained on 2017-22 (rows whose trade ended before 2023) scores 2023-24; model retrained on 2017-24
  (ended before 2025) scores 2025-26. 2017-22 in-sample results are shown for reference only.
- Trade rule: at each hour close, expected R = p x T - (1 - p) - spread/stop; take the side with the higher expected R
  if it is >= +0.20R. Runner uses the 10R model. Skip if the stop is under 3 x the spread. One trade at a time per
  market and candidate.
- Candidates: 3 groups x 2 stop sizes x 4 exits (10R, 20R, 30R, runner) = 24.
- Also shown: how well the model ranks hours (AUC; hit rate of its best tenth of hours vs all hours) in 2023-24 and 2025-26.

## Pass (each candidate) - ALL of
1. CHECK 2023-24 (model never saw it): >= 50 trades, average >= +0.20R, monthly t >= 2.0, more than half of the group's
   markets positive (FX >= 4 of 7, crypto both), beats >= 95% of 200 random-timing draws (each trade swapped for the
   same market's same-hour, same-side trade on a random day within +-60 days, same stop size and exit), and the same
   trades re-priced at 1.5 x today's spread stay > 0.
2. EXAM 2025-26 (model retrained on 2017-24): average > 0, $/month > 0, and at 1.5 x spread > 0.
Shown: win rate, longest losing streak, worst drop in $, $/month at $33 a trade, old recorded-spread average.
Lot-size check at $1,650 for any pass.
Tool: `tools/round29.py` -> `results/round29/results.txt`.

## Result (2026-12-01, `results/round29/results.txt`, extra `results/round29/news_extra.txt`): 0 of 24 pass
Checks: the trade engine matches round 28 on 1,200 of 1,200 trades; 120 stored rows re-computed from the raw minute
files by a slow independent loop (features 120 / 120, 10R labels 240 / 240 match). 2.6 million simulated trades.

**Without any prediction the big target comes first LESS often than a coin toss** (2017-22, stop 0.10 ATR, 10R):
FX 5.7%, gold 8.4%, crypto 8.2% vs 9.1% - the spread is a big part of a tiny stop. Average trade at today's costs:
FX -0.26R, gold -0.10R, crypto -0.09R.

**The model can only rank hours a little.** On the unseen years its AUC is 0.49-0.76 (0.5 = chance); its best tenth of
hours hits 10R 8.0% (FX), 7.5-8.1% (crypto), 8.4% then 14.1% (gold) - still under the 9.1% needed except gold in 2025-26.
On the years it learned from (2017-22) it looked brilliant (+0.8 to +6.6R a trade) - that is memorising, not predicting.

| Closest candidates | 2023-24 (unseen) | 2025-26 (unseen) | Why it fails |
|---|---|---|---|
| Gold, 0.25-ATR stop, 10R | 199 trades, +0.23R, $62/month, t 0.81 | 139 trades, +0.39R, $78/month | t far under 2.0; drop -$1,516 |
| FX, 0.25-ATR stop, 20R | 59 trades, +0.67R, $54/month, t 0.97 | 87 trades, +0.16R, $20/month | t, only 3 of 7 markets |
| Gold, 0.10-ATR stop, 10R | 470 trades, -0.13R, -$84/month | 468 trades, +0.44R, $298/month | lost in 2023-24; 2025-26 = gold rally (every gold hour made money) |
| Crypto, 0.25-ATR stop, 30R | 301 trades, +0.25R, $105/month, t 0.81 | 225 trades, +0.41R, $132/month | worse than random timing (42%); drop -$2,150 |

Single predictors (part 1): nothing lifts the hit rate much and keeps it. FX: avoid 4 pm NY (2%) and markets whose spread
is large vs their daily range; London open (3 am) best but fades (6.8% -> 6.0%). Gold: near the 20 / 55-day high and long
side best (10% / 10.4%). Crypto: quiet markets hit 10.9% in 2017-22 but only 5.4% in 2023-24 (the squeeze edge died).
Extra (not a gate): entering at the Fed-decision minute (14:00) hit 10R 12% (gold) / 13% (crypto) on 79 Fed days, but
minute data cannot show the slippage and spread jump at that minute -> not trusted, needs tick data.
Status: FAILED. No bot written, live bots NOT changed.
