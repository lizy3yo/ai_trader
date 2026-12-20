# FX crosses + 16 years of hourly data (written 2026-11-28, before any result)

User: "generate more strategies specially for gold and 7 major pairs and also etc ... create me a concrete strategy ...
dont stop". The 21 XM FX crosses (EURGBP EURJPY EURCHF EURAUD EURCAD EURNZD GBPJPY GBPCHF GBPAUD GBPCAD GBPNZD AUDJPY
AUDNZD AUDCAD AUDCHF NZDJPY NZDCAD NZDCHF CADJPY CADCHF CHFJPY) were never tested in this project. Some are known for
ranging (AUDNZD, EURGBP, EURCHF, AUDCAD, NZDCAD), the yen crosses for trending. Their hourly MT5 history was exported
read-only (H1 from late 2010, ~16 years). The 7 majors and gold are run the same way on their MT5 hourly files
(majors from 2010, gold from mid-2013), which also gives them 2011-2016 data the 2017-26 searches never used.

## Rules
The same 102-entry library as `results/ADAPTIVE_PLAN.md` (F1 Donchian, F2 EMA cross, F3 Keltner breakout, F4 trend dip
RSI(2), F5 Bollinger band reversion, F6 momentum turn; long / short; 1-hour, 4-hour, daily), same simulator (`tools/adaptive.py`).
Bars on New York time; 4-hour from the hourly file, daily from the D1 file.

## Costs
Spread per bar = 1.1 x the larger of the bar's MT5 spread and the median 2023-26 MT5 spread for that New York hour (the
MT5 hourly spread field runs ~5% below the recorded 1-minute spread; older years sometimes show odd low values).
Gold: the same rule, as a share of price. Today's XM swaps for every 17:00 NY rollover (Wednesday x3).

## Periods and pass (fixed now)
BUILD 2011-2018, CHECK 2019-2022, EXAM 2023-2026 (gold starts mid-2013).
- Per market x entry: BUILD per-day t >= 3 with >= 60 trades and positive with double spread -> CHECK average R > 0 and
  t >= 1.5 -> EXAM average R > 0 = PASS. (About 2,500 tries: ~0.1 would pass by chance.)
- Per entry pooled over the 21 crosses: BUILD t >= 3, CHECK t >= 2, EXAM > 0 = family PASS.
Passes are then shown with trades per month, $ per month at $10 risk, worst month and drop, and per-year results.

## Result (2026-11-28, `results/crosses.txt`): FAILED, nothing survives even the first stage
1.85 million trades. Per cross x entry: 0 reach BUILD t >= 3. Pooled over the 21 crosses: the best entry builds at
t 0.5 and every entry is negative in CHECK 2019-22. The 7 majors and gold on 2011-2026 hourly data: 0 survive BUILD
2011-18. Standard chart rules do not make money on the XM crosses either.
