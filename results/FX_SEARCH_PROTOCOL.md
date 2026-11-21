# FX majors search protocol (Round 20, 2026-11-14) — written BEFORE any results

Question from the user: "can't you find any strategy that works on the major pairs, M1 to D1,
like you found for gold and the S&P 500?" Until now only EURUSD went through the full factory
(round 5, 0 finalists); the other six majors were only tested with YouTube/ICT rules on M1/M5.

## Markets and costs
EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD — `research_<pair>.yaml`.
Spread floor = 1.3x the median recorded M1 spread over the last 30 days (2.5–3.6 pips; real
tick medians are 2.0–3.0 pips, so costs are slightly conservative). Wider recorded bar spreads
are used when they occur. Swap = today's XM swap (points), scaled with price; note that FX swap
history changed a lot with interest rates, so carry is only approximate on old data.

## Data (data/<pair>_<tf>.csv, exported 2026-11-14)
| TF | bars used | span |
|---|---|---|
| M1 | 99,999 | Aug 2026 → Nov 2026 (~3 months, weakest) |
| M5 | 99,999 | ~16 months |
| M15 | 99,999 | Nov 2022 → |
| M30 | 99,999 | Oct 2018 → |
| H1 | 99,999 | Oct 2010 → |
| H4 | 40,000 (`max_bars_tf`) | ~2000 → (pre-1999 history is synthetic, excluded) |
| D1 | 6,900 (`max_bars_tf`) | ~2000 → |
Each split: 60% train / 20% validation / 20% locked test.

## Strategies (fixed list, no additions after results are seen)
124 studies in `grids/fx/`, generated mechanically from the existing library (the same grids used
on gold/S&P; one study per unique strategy+grid): trend (lt_donch, lt_keltner, lt_macross,
lt_pullback, lt_tsmom, lt_mtf), mean reversion (lm_meanrev rsi2/ibs/z/bb/n-low, long and short),
calendar (lm_calendar: turn of month, NFP, FOMC, pre-holiday, day of week), session (ls_orb
Asia/London/US, ls_tod, ls_dlvl), bars/volatility (ls_bars, ls_squeeze, ls_volreg), ICT
(fvg_retrace, lq_sweep, ob_retest), and the user's framework wrapper fw_wrap (22 entry families incl.
FVG, order block, SMC, liquidity sweep, supply/demand, structure, Elliott, EMA cross, MACD, RSI2,
Bollinger, Keltner, Donchian, squeeze, inside bar, momentum; EMA200 trend + ATR stop + RR 1.5/2/3).
Timeframes: swing/indicator families M1, M5, M15, M30, H1, H4, D1; session/intraday families
M1–H1; calendar M15–D1. About 27,600 configurations. Registry: `results/registry_fx/`.

## Pass rules (unchanged factory, `tools/factory.py`)
practice (train avgR > 0) → quiz (val avgR > 0, val t ≥ 1) → luck bar (train+val t ≥ 3.0, ≥ 30
trades) → coin flip (beats random entries, p < 0.05) → +50% spread still positive → ≥ 60% of grid
neighbours positive. Passing all = FINALIST.

## Final exam
At most the best finalist per pair × effect (max 10 exams), each run ONCE on the locked test split
with `tools/final_exam.py` (`--max-bars` = that timeframe's cap). PASS = test avgR > 0, t ≥ 2,
p_random < 0.05. Because ~27,600 configurations are searched, ~5% false "luck bar" passes are
expected; only an exam pass counts as a found strategy. A pass then goes to demo forward testing,
not straight to live money.
