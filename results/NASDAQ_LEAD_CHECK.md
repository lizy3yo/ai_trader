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

## Long-history test (plan written 2026-11-27, before running it)
The MT5 "Max bars in chart" limit was raised by the user; XM serves US100Cash 1-minute bars back to 2017. The rule was
picked on Jul-Nov 2026, so 2017 -> Jun 2026 is history it has never seen.
- What runs: the demo bot's own code (`bot/strategies/nq_lead.py`, `config_nq_lead.yaml`) through the bot backtester:
  one position at a time, $500 start, 2% risk, XM bar spreads (floor 2.9 points), min lot 0.1.
- Main number: R per trade over 2017-01 -> 2026-06 (unseen period).
- PASS (all needed): average > +0.05R per trade; luck score >= 3 counted per DAY (daily R sums, since trades are
  intraday); more than half of the calendar years positive; both halves of the period positive.
- Report also: per year, per session, and the research-version check (overlapping trades allowed is not run here).
- A fail means the 4-month result was luck/regime: the bot stays off real money (demo only, or dropped).

### Amendment (2026-11-27, after the first run stopped in Jan 2017, before seeing 2017-2026)
The first run halted at the bot's $100 equity floor in Jan 2017 (2016-11 -> 2017-01: 119 trades, -0.71R), so the
unseen years never ran. Cause found: XM's recorded US100 spread was a flat 250-300 points (2.5-3 index points) while
the median 1-minute range was 0.7 points in 2016-17 (9.3 points in 2026), so the spread cost ~0.3R per trade then vs
~0.03R now. Two runs, both over the whole history with the equity floor and daily stop switched off (research only):
- A (the pre-registered test): XM's recorded bar spreads. Verdict = the PASS rules above.
- B (information, not the verdict): today's cost level, spread = 0.0108% of price (290 points at 26,775), to show whether
  the entry itself has an edge when costs are as low as they are today.

### Long-history result (2026-11-27): FAIL
Demo bot code, bot backtester, R per trade (research account, no equity floor):
- A, XM's recorded spreads (the pre-registered test): 775 trades 2016-11 -> 2017-12, -0.58R per trade, 19% win, per-day
  luck score -12.2 (the research account was spent by 2018, so later years did not trade).
- B, today's cost level, 2016-11 -> 2024-05: 2,828 trades, -0.13R, every year negative (-0.03 to -0.31R).
- C, today's cost level, 2021-01 -> 2026-06 (re-run to cover the years B could not trade): 3,740 trades, -0.06R, per-day
  luck score -3.2; 2021 -0.10, 2022 -0.04, 2023 -0.03, 2024 -0.09, 2025 -0.08, 2026 H1 +0.12. Jul-Nov 2026: +0.06R.
Verdict: the entry has no edge over 2016-2026 even at today's low costs; the Jul-Nov 2026 result was a short good phase.
Not for real money. The bot (`nq_lead`) stays in the project for reference / demo observation only.
