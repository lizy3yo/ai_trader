# Round 122 plan (written 2026-12-24, before any result of this round): 4h 200 EMA trend filter + 20/50 crossover entry on any chart

User: "4h trend 200 ema and then a crossover 20 50 only buy when above the 200 and sell only below / entry can be 5 15 1h or anything".

## The rules (buys; sells mirrored). Closed bars only
1. 4h trend: P200 = the last closed 4h candle is above the 4h 200 EMA / P200X = P200 and the 4h 20 EMA above the 50 (the other way to read the sentence) / NONE = no filter, to see what the 200 adds.
2. Entry chart 5m / 15m / 30m / 1h / 4h: the 20 EMA crosses above the 50. Neighbours and the user's other sets, 16 in all: 20/50, 13/50, 21/50, 10/50, 20/34, 20/89, 21/89, 34/89, 8/21, 9/21, 10/20, 5/20,
   50/100, 50/200, 8/13/21, 8/13/21 + 20/50.
3. Candle on the cross bar or the next 5 bars with the EMAs still lined up: none / COLOR / CLOSE / ENGULF. Entry at the next bar's open, the trend filter must hold then.
4. Stop: ATR2 = 2 x ATR(14) of the entry chart / LOW1 = the entry candle's low - 1 x ATR (at least 0.5 ATR).
5. Take profit 1R / 2R / 3R / 5R / HOLD (until invalidated) / FLIP (until the EMAs cross the other way on the entry chart). Invalidated, for every exit = a 4h candle closes on the other side of the 200 EMA
   (P200X: or the 4h 20/50 crosses back). 30-day cap. One trade at a time per market.
16 x 4 x 5 x 3 x 2 x 6 = 11,520 tries per group, 34,560 in all. Main question: P200, 20/50, no candle, each chart.
## Pass
As round 121: gate (2017-22 n >= 100, > 0, t >= 2; both later periods > 0; all > 0 at 1.5x spread), beats >= 90% of 200 random runs per period (random bars of the same chart, 4h trend state and side, same
stop and exit; drawn from 6,000 random bars per side and period), >= 60% good neighbours, adds money to our bots in all periods. Luck count and by-hand numbers as before.
Checks: fast engine vs the plain minute engine, signals and trend against plain loops. Tool `tools/round122.py` -> `results/round122/results.txt`.

## Tougher checks (written 2026-12-24, after the main run, before these checks were run)
One setting passed everything: crypto 1h, no 4h filter, 50/200 crossover, a close above the last candle's high (below its low for sells) within 5 bars, stop 2 ATR, hold (at most 30 days). Four rounds and
about 410,000 tries were made today, and luck alone gives about 4 settings that beat random, so it must also survive, all of these:
A. Rebuilt with separate plain code: same trades.
B. Parameter variants, one change at a time: EMAs 40/160, 45/180, 55/220, 60/240, 50/150, 50/250, 40/200, 60/200; stop 1.5 / 2.5 / 3 ATR; longest hold 15 / 20 / 45 / 60 days; candle wait 3 / 8 bars, no candle;
   30-minute and 2-hour bars; 1-hour bars shifted by 30 minutes. 21 variants: >= 80% positive in all periods, and >= 60% add money to the Keltner bots in all periods.
C. Positive in all periods at 2x spread, and when filled one bar (1 hour) late.
D. Bitcoin and Ethereum each positive in all periods.
E. Every period still positive without its two best trades.
F. Beats >= 90% of 1,000 random runs per period, drawn from all 1h bars (not a sample).
Also shown: buys and sells, years, worst drop, losing run, the money together with the bots.

## Result (2026-12-24): the user's rule 0 pass; one other crossover passes the plan's checks, then misses one tougher check -> WATCH, nothing built
(`results/round122/results.txt`, `check.txt`, `robust.txt`)
- Checks (gold, EURUSD, BTCUSD): 3,000 trades and 23,820 signals against plain versions, 0 different; 0 4h bars on the wrong side of the 200 EMA.
- **The user's rule (P200, 20/50, no candle):** FX 0 of 60 settings positive in all periods; gold 3 of 60, 0 gate; crypto 4 of 60, 1 gate, 0 beat random. By chart, average of stops and exits, $ a trade:
  FX 5m $-14.83 / -15.47 / -16.22, 1h $-3.29 / -1.69 / -5.20; gold 5m $-4.54 / -4.09 / +1.43, 1h $+1.85 / -1.60 / +9.20, 4h $-1.55 / -3.78 / +24.17; crypto 5m $-7.32 / -14.58 / -13.98,
  1h $+14.10 / -5.50 / -1.18, 4h $+29.79 / -1.58 / +7.16.
- **The 200 EMA filter helps a little on gold and crypto on the slower charts, not on FX** (20/50 on 1h, without -> with: gold $+0.77 / -3.18 / +3.12 -> $+1.85 / -1.60 / +9.20; crypto $+6.13 / -3.63 / -5.18 ->
  $+14.10 / -5.50 / -1.18). The slower the chart the better; 5m is the worst everywhere (spread).
- Best 20/50 version (seen after): gold 1h, P200, engulfing, stop candle low - 1 ATR, 3R: $+4.37 / +6.06 / +24.07 a trade, $8 / 11 / 31 a month, 32% wins, 10 losses in a row, worst drop $338; t 0.8, not proven.
- Whole grid: gate FX 0, gold 2, crypto 507 -> 5 beat random (luck about 4), all 5 crypto with good neighbours -> 1 adds money.
- **That one: crypto (BTC + ETH) 1h 50/200 crossover + close above the last candle's high within 5 bars, no 4h filter, 2 ATR stop, hold 30 days:** $+69.41 / +40.81 / +22.75 a trade, $226 / 184 / 115 a month at
  $33 a trade, 15% wins, 35 losses in a row, worst drop $1,357, worst month $-379, best $+2,114; with the Keltner bots $17.70 / 23.39 / 14.76 a week against 14.01 / 17.84 / 4.43 at the same worst drop.
- Tougher checks: A same trades (221 of 221) pass; B 19 of 21 variants positive (90%) pass, but **only 7 of 21 (33%, needed 60%) add money to the bots: FAIL**; C 2x spread and one bar late pass;
  D both coins positive pass; E without the two best trades of each period pass (without the best five 2023-24 and 2025-26 are negative); F beats random 99.9 / 91.6 / 90.7% pass.
  Reading: a real-looking trend edge of its own, mostly the same moves the Keltner bots already catch, living on a few big trades. The best crossover so far. WATCH, a candidate for a demo test.
