# Round 30 plan (written 2026-12-01, before any result): catch the big move, predict when it ends, reverse

The user: "we can catch the big move always; find a new way; it does not need to be 1:10; it should also predict when to
stop and when the market will reverse". Own design, no questions. Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD,
AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, NY time). Periods: model learns 2017-22, tested on 2023-24 (unseen),
re-learns 2017-24, tested on 2025-26 (unseen).

## The question, made exact
At every hour close: which comes first - price UP by k daily ranges (ATR) or DOWN by k ATR? k = 0.5 (small move),
1 (a day's move), 2 (a swing). A coin toss is right 50% of the time; being right 55% gives +0.10 R a trade before costs
(R = k ATR), and the spread is only 1-10% of such a move (not 18-56% as with round 29's tiny stops). A model that knows
"which way the next big move goes" can also tell when the current move is over: when its answer flips, exit and reverse.

## Part A (description): the best case with hindsight
Turning points of every swing of at least k ATR (hourly closes, zigzag). How many big swings a month, how big, how long,
and what perfect timing would earn per month (in R and $ at $33 per R, before costs). The real systems below are
compared with this.

## Part B: a model that predicts the direction of the next big move
Label: +1 if the bid reaches close + k ATR before close - k ATR (within 20 days; unresolved or same-minute rows dropped).
Predictors (all known at the decision minute): round 29's 23 (time, news, ranges, momentum 1h-20 days, 20 / 55-day
location, EMA50, position in today's / 24h range, volume, spread) in up/down form, plus "is the move tired?" signals:
distance to the 20 / 55-day high AND low, the current swing leg (size, age, pull-back from its extreme; causal zigzag of
1 ATR), RSI(14) and RSI(2) hourly, RSI(14) daily, up/down days in a row, distance from hourly EMA20 / EMA100, Bollinger
z-score (20 hours), position in the 5-day range.
Model: gradient-boosted trees (HistGradientBoostingClassifier, depth 3, 200 rounds, learning rate 0.05, min 1,000 rows
per leaf, no tuning), one per group (FX, GOLD, CRYPTO) and k, walk-forward as above (training rows must end before the
test period). p = model's chance that the up move comes first.

## The trading rules (3 per group and k = 27 candidates); 1R = k ATR at entry; $ = R x $33
- **BET**: p >= 0.55 buy, p <= 0.45 sell; exit at +k ATR (target) or -k ATR (stop), 20-day limit. One trade at a time.
- **ALWAYS-IN (stop and reverse)**: long when p >= 0.52, short when p <= 0.48, otherwise keep the position; when the
  model flips, close and reverse at the next minute. Safety stop k ATR from entry (then flat until the next signal).
- **CONFIDENT-ONLY**: enter long at p >= 0.55 (short at <= 0.45); exit when p falls back under 0.50 (over 0.50 for
  shorts) - reversing straight away if it is already past 0.45 / 0.55. Same safety stop.
Signals at hour closes; orders fill at the next minute's open (buy at the ask, sell at the bid); stop wins ties; swaps
per night (price-scaled); today's XM spreads (`tools/round27.py` "today").

## Pass (each candidate) - ALL of
1. 2023-24 (unseen): >= 50 trades, average >= +0.05 R, monthly t >= 2.0, more than half of the group's markets positive
   (FX >= 4 of 7, crypto both), beats >= 95% of 200 random-timing draws (each trade swapped for the same market's trade on
   a random day within +-60 days at the same clock time, same side, held as long, same safety stop), and > 0 at 1.5 x
   today's spread.
2. 2025-26 (unseen, model re-learnt on 2017-24): average > 0, $/month > 0, and > 0 at 1.5 x spread.
Shown too: how often the model's direction is right (all hours and its most confident tenth), win rate, trades a month,
longest losing streak, worst drop, old recorded-spread result. Lot-size check at $1,650 for any pass.
Tool: `tools/round30.py` -> `results/round30/results.txt`.

## Result (2026-12-01, `results/round30/results.txt`): 0 of 27 pass
Checks: direction labels re-computed by a slow minute loop (360 / 360 match); the swing features re-computed on data cut
at the decision hour (45 / 45 match - no look-ahead); the ALWAYS-IN and CONFIDENT systems re-run minute by minute
(gold and ETH: same trades, same total R to 4 decimals).

**The money is there with hindsight**: buying every bottom and selling every top of the 1-day-range swings would make about
$430-640 per market per month at $33 per daily range (5-8 swings a month, each ~2.3-2.5 daily ranges, 60-76 hours long).

**But the direction of the next move cannot be called on years the model has not seen:**
| Group | Right on years it learned from (2017-22) | Right on unseen 2023-24 | Right on unseen 2025-26 | Price went up first anyway (unseen) |
|---|---|---|---|---|
| FX (k = 0.5 / 1 / 2) | 59% / 62% / 66% | 50% / 49% / 50% | 52% / 52% / 53% | 50-52% |
| Gold | 68% / 73% / 80% | 51% / 54% / 56% | 55% / 59% / 59% | 51-65% (gold rally) |
| Crypto | 65% / 70% / 76% | 51% / 51% / 48% | 51% / 50% / 49% | 46-57% |
Its most confident tenth of hours was right 73-98% on the past and 42-56% on unseen years (gold 55-73%, in line with
gold's rise). FX and crypto = coin toss.

Trading systems on unseen years ($ at $33 a trade): FX lose $15-440 a month in every version; crypto -$115 to +$47;
gold +$1 to +$46. Best: gold k=2 BET (2023-24 +0.19R, t 1.81, $20/month; 2025-26 +0.01R, $1/month) and gold k=0.5
CONFIDENT (+$42 / +$46 a month, t 1.07 / 1.20) - too small and too weak. The model's "reverse now" signal is therefore a
coin flip too: it cannot tell when a move has ended.
Status: FAILED. No bot written, live bots NOT changed.
