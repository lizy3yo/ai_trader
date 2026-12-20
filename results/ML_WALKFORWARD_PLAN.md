# Tailored model: walk-forward gradient boosting on 14 markets (written 2026-11-28, before any result)

User: "we have the data, the best thing we can do is tailor a strategy for it". Every rule so far was written by a
person. Here a model is fitted to the data, and the only defence against fooling ourselves is that it always trades a
year it has never seen. (A gradient-boosting model on gold alone failed in an earlier round; this one is multi-market,
uses cross-market facts and is scored after the real spread.)

## Data
XM 1-minute bars 2017-2026 (`data/m1/`), turned into 30-minute bars on New York time. Markets: EURUSD, GBPUSD, USDJPY,
USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, ETHUSD, US500Cash, US100Cash, US30Cash, GER40Cash.
Decision bars: 03:00-16:00 NY; every trade is flat by 17:00 NY (no swap).

## Facts the model sees (all known at the bar's close)
Moves over 1/2/4/8/16/48 bars and distance to the day's open, yesterday's high / low (all in ATR units); position in the
day's range; 20-bar z-score; RSI(2), RSI(14); ATR(14) / ATR(200); volume vs its 20-bar mean; spread / ATR; NY hour,
weekday; market id; S&P 500 move over 1/4 bars, a US-dollar basket move over 1/4 bars, gold and Bitcoin 1-bar moves.
Target: move from the next bar's open to the close H bars later, in ATR units (clipped at +/-5).
Model: scikit-learn HistGradientBoostingRegressor, fixed settings (300 trees, learning rate 0.05, 31 leaves, at least
200 rows a leaf, L2 1.0). No tuning of the model itself.

## Trading the prediction
Long if prediction > thr, short if < -thr, and only if |prediction| > the spread / ATR at that bar. Entry next bar open
(buy at the ask), stop 1.5 x ATR (checked on 30-minute highs / lows, stop first), exit at the close H bars later.
One position per market at a time. Result per trade R = profit / the stop distance, after the recorded spread.

## Walk-forward and choice
For each year Y = 2019 ... 2024: train on 2017 ... Y-1, trade Y. The 6 blind years pooled = DEVELOPMENT.
Grid (9): H = 2 / 4 / 8 bars (1 / 2 / 4 hours) x thr = 0.1 / 0.2 / 0.3 ATR. Pick the one with the best per-day luck
score over DEVELOPMENT that averages >= 1 trade a day. Then EXAM once: train on 2017-2024, trade 2025-2026.

## Gates
1. DEVELOPMENT (blind 2019-24): average >= +0.05R, per-day t >= 3, >= 4 of 6 years positive, >= 1 trade a day.
2. EXAM 2025-26: average > +0.03R, per-day t >= 2, at least half the months positive.
3. Double spread on the exam trades still > 0.
4. Leak check: the same pipeline trained on shuffled targets must give about nothing (|t| < 2) in DEVELOPMENT.
Passes all -> money on $500 at 2% and a demo bot. Anything else -> recorded as failed.

## Result (2026-11-28, `tools/ml_walkforward.py dev` -> `results/ml/dev.txt`): FAILED at gate 1, exam not run
About 980,000 decision bars; 18 blind yearly fits (train on the past, trade the next year, 2019-24).
All 9 settings lose after the recorded spread: 2.5-26 trades a day, -0.014R to -0.070R a trade, luck score -0.6 to -6.1,
0-4 of 6 years positive. Chosen (H 2 bars, thr 0.3): -0.014R, t -0.6, 2.5 trades a day -> gate 1 FAIL.
Best single markets in that setting: gold +0.085R (t 0.9), GER40 +0.048R (t 0.9), US100 +0.029R: noise level.
Before costs the model does learn something: prediction-vs-outcome correlation +0.017 to +0.023, and its strong calls
catch +0.09 to +0.14 ATR of the move, but they cluster where the spread is 0.3-0.5 ATR. Same wall as every other
high-frequency search: a small real edge that is smaller than XM Standard's spread. The exam and leak check were not run,
since nothing reached them.
