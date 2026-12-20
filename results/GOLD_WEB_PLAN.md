# Gold strategies from GitHub / MQL5 / papers (written 2026-11-28, before any result)

User: "tailor a strategy for gold that we can trade on 5, 15 min and so on; have you looked at GitHub repos and sites?"
Two read-only research passes (GitHub; MQL5 / TradingView / QuantConnect / papers / quant blogs) found mostly SMC, ML or
indicator-stack bots without rules, and several authors whose own strategies failed out of sample. The precise candidates
not already in `results/yt_hunt/TESTED_FAMILIES.md` are tested here. No code was downloaded or run; rules re-built.

## Candidates (settings fixed from the source; where the source leaves something open, my choice is fixed here)
G1 Kalman regime, 15-min (github vrd07/Quant_Trading EA_KalmanRegime): Kalman line (Q 1e-5, R 0.01), slope = k[t]-k[t-2];
   TREND regime when the 20-bar stdev of log returns > its 100-bar mean, else RANGE. TREND: ADX(14) >= 17, close above
   the line this bar and 4 before, slope > 0 -> long (mirror short). RANGE: z = (close - line) / 20-bar stdev of that gap;
   z < -2 and RSI(14) < 42 -> long; z > 2 and RSI > 65 -> short. Shorts need the 1-hour close < 1-hour EMA(50). Entry hours
   UTC 1-4, 7-8, 10-12, 15-23; 2-bar cooldown. Stop 1.5 x ATR(14) (source "33" has no unit), target 2R; no time exit.
G2 Squeeze breakout, 15-min (same repo): coil = ATR(14) at or below its 20th percentile of the last 100 bars and the
   Kalman line flat (|10-bar change| < 0.5 ATR), in any of the last 5 bars; then ATR(14) above its value 5 bars ago and a
   close beyond the prior 20-bar high / low -> trade that way. Stop 1.5 ATR, target 2R.
G3 Trend follow, 1-hour, long only (github maker-tung/xauusd-trend-follow): previous close > EMA(200) and ADX(14) >= 20,
   then any of: MACD(12,26,9) crosses up, Stochastic(14,3) %K crosses above %D with %K < 60, EMA(9) crosses above EMA(21).
   Stop 1.25 ATR, target 6 ATR, out after 60 bars.
G4 Cost-gated stretch fade, 5-min (github MT5-Automation-Labs gold scalper): z = (close - SMA50) / stdev50 (lookback not
   given: 50 fixed here); |z| >= 2.2 and |z| smaller than on the bar before; ADX(14) <= 22; ATR between 0.4x and 2x its
   50-bar mean; stdev50 >= 3 x spread and distance to the SMA >= 4 x spread -> fade toward the SMA. Exit: close back across
   the SMA or |z| < 0.2, or 40 bars; stop max(2.5 ATR, $8).
G5 Flight to gold (Baur & Kuck 2020): if the S&P 500 (US500Cash) 16:00-to-16:00 NY return is in the worst 5% of the
   previous 250 days, buy gold at 16:00 NY, exit 20:00 NY; stop 1 x ATR(14, 1-hour).
G6 Conditional momentum into the COMEX settlement (Baltussen et al. 2021; Xu et al. 2020): at 13:00 NY trade in the
   direction of gold's move since the previous day's 13:30; exit 13:30. Stop 1.5 x ATR(14, 30-min).
G7 London first-hour fade (MQL5 blog 780305): if the 08:00-09:00 London range >= 1.16 x the average of the previous 20
   days' first-hour ranges, fade the first hour's direction at 09:00, exit 13:00 London; stop = 1 x the first-hour range.
G8 Gold evening long (MQL5 blog 779464): Monday-Thursday buy at 18:00 NY, exit 03:00 NY; disaster stop 2 x ATR(14, 1h).

## Costs and scoring
XM 1-minute gold 2017-2026, recorded spread on every fill (buy at the ask), XM's current gold swap for any 17:00 NY
rollover held (long -$0.79/oz, short +$0.17/oz, Wednesday x3). Bar rules: signal on the closed bar, entry at the next
bar's open, stop / target checked on bar highs and lows (stop first). R = profit / the stop distance.

## Pass (nothing is tuned, so each is judged on all periods)
Positive in BUILD 2017-22, CHECK 2023-24 and EXAM 2025-26; per-day luck score over 2017-26 >= 2.5; positive with double
spread. Long-only rules (G3, G5, G8) must also beat random long entries with the same exits (gold rose a lot 2017-26).
8 candidates: about 0.05 would pass all of this by luck.

## Result (2026-11-28, `tools/gold_web.py` -> `results/gold_web.txt`): 0 of 8 pass
| Candidate | Trades/month | Avg R | t | Build / Check / Exam | Double spread |
|---|---|---|---|---|---|
| G1 Kalman regime 15m | 57 | -0.113 | -6.6 | -0.147 / -0.057 / -0.065 | -0.238 |
| G2 Squeeze breakout 15m | 14 | -0.211 | -6.5 | -0.287 / -0.173 / -0.035 | -0.349 |
| G3 Trend follow 1h, long | 9 | -0.067 | -1.0 | -0.163 / +0.143 / +0.039 | -0.133 (does not beat random longs) |
| G4 Cost-gated stretch fade 5m | 15 | -0.065 | -4.0 | -0.040 / -0.051 / -0.112 | -0.110 |
| G5 Flight to gold after S&P crash | 2 | -0.088 | -1.5 | -0.133 / +0.000 / +0.001 | -0.157 |
| G6 Momentum into COMEX settle | 21 | -0.056 | -8.5 | -0.066 / -0.043 / -0.039 | -0.117 |
| G7 London first-hour fade | 6 | -0.044 | -1.4 | -0.077 / +0.076 / -0.074 | -0.093 |
| G8 Evening long 18:00-03:00 Mon-Thu | 17 | +0.018 | +1.1 | -0.013 / +0.100 / +0.030 | -0.038 (beats random longs) |
The GitHub authors' own small edges (PF 1.15 on 2025-26 for G1) do not survive XM's spread over 2017-2026. G8 is the only
one above zero and beats random longs, but it is negative in 2017-22 and with double spread: not an edge.

Amendment (2026-11-28, before re-running): the first run charged today's gold swap (-$0.79/oz a night, quoted at ~$4,070 gold)
in every year. The live bot's backtester scales it to the price at the time (config.yaml swap_ref_price 4070), so 2017-19
nights cost ~1/3 as much. Re-run with the same scaling; nothing else changes.

## Corrected run (swap scaled to price; `results/gold_web.txt`): still 0 of 8
Changed rows: G1 -0.093R (t -5.4); G3 +0.011R (t 0.2; build -0.059, check +0.202, exam +0.046; does not beat random longs);
G5 +0.004R (t 0.1). G2, G4, G6, G7, G8 unchanged (little or no overnight holding). No candidate passes.
