# Nasdaq lead: why it is not proven yet (checked 2026-11-24)

Rule: "Gold Scalping" video entry (1-hour + 15-min structure agree, 15-min zone, 1-min sweep + close back) on
US100Cash with the usual exits (stop 1.5 x ATR(15-min), target 1.5R, H1 EMA200 side, flat 16:00 NY).
Code: `tools/video_batch_test.py` (gold_scalp_market) + `tools/video_usual_test.py`; trades in
`results/video_usual/trades.csv`.

## Code audit
No look-ahead found: trend, zones and targets use only closed 15-min / 1-hour candles; 1-min swings are
confirmed 2 bars later (`tools/tjr_test.swings`); entry at the next 1-min open at the real ask/bid.

## Results (test period 2026-07-14 -> 2026-11-12, 1-minute data)
- 952 trades, +0.15R per trade, luck score 4.0 (trade level), costs only 0.045R per trade.
- All 9 stop/target settings positive (+0.02 to +0.15R).
- Every month positive (Jul +0.17, Aug +0.14, Sep +0.24, Oct +0.09, Nov +0.10).
- Sessions: Asia +0.24, London +0.11, Overlap +0.10, NY afternoon +0.02.

## Why it is NOT proven
1. **Only 4 months** of 1-minute data.
2. **Best of 1,782 combinations** (18 rules x 11 markets x 9 settings): with that many tries, the best luck
   score expected from pure chance is about 3.9; it scored 4.0.
3. **Counted per day** (trades overlap in time): luck score 2.34 (pass mark 3), 54% of days positive.
4. **The same rule loses on 10 of 11 markets**, including the S&P 500 (-0.13R, luck score -3.5), which moves
   almost in lockstep with the Nasdaq.

## Fresh-data exam (MT5 bars Nov 12-23, after the test ended; read-only download)
- Nasdaq: 38 trades on 8 days, +0.25R per trade, total +9.6R, 3 of 8 days positive (carried by Nov 17, Nov 19);
  all 9 settings positive.
- S&P (same rule): 33 trades, +0.26R; it lost in the test period, so these days were likely good for the
  rule on both indices (market conditions), not proof of a Nasdaq-only edge.

## Verdict
Promising and cheap to trade (low cost per trade), but still unproven: the numbers are compatible with luck.
Decide with a demo forward test set in advance: about 60 trading days (~250 trades); keep it if the average
stays above +0.05R per trade and the per-day luck score reaches 2 or more.
