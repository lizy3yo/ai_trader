# Deep-history check of the gold / FX rules that held up 2017-2026 (written 2026-11-28, before any result)

Follows `results/ADAPTIVE_PLAN.md` (the quarterly picker failed: re-picking last 2 years' winners made +0.02R, t 0.6).
A look at the whole 102-rule library on 2017-2026 found 28 gold / FX entries positive in all three periods (2017-22,
2023-24, 2025-26), positive with double spread and with >= 60 trades. All 28 are LONG trend or long-dip rules on GOLD,
USDJPY, USDCAD and EURUSD - the markets that rose. They were picked by looking at all of 2017-2026, so that period can no
longer judge them. The data from BEFORE 2017 has never been used for them: MT5 hourly bars exist for the FX majors from
late 2010 and for gold from mid-2013 (gold fell from $1,600 to $1,050 in 2013-15 - a real test for long-only gold rules),
and daily bars much earlier (gold daily from 2001, FX daily from the 1990s).

## Test
- Candidates: exactly those 28 entries (list in `results/deep_history.txt`), same code as `tools/adaptive.py`.
- Period: everything before 2017-01-01 that exists (1h / 4h: FX 2011-2016, gold mid-2013-2016; daily: 2002-2016 for
  all 8 markets).
- Costs: no recorded spreads that far back, so each bar pays the median recorded XM spread of 2023-2026 for its New York
  hour (gold scaled to the price of the time as a share of price; FX in pips). Today's swaps (gold long swaps are much
  more negative today than in 2013-16, so this is harsh for gold longs).
- Control: the same check for ALL 102 entries x 8 markets, to see whether the 28 do better than the rest before 2017
  (does "worked 2017-26" carry over at all?).

## Pass (per entry)
Before 2017: >= 30 trades, average R > 0, per-day t >= 2, positive with double spread. Entries passing BOTH eras form the
concrete strategy; its whole-history portfolio (2011-2026, $10 risk a trade) is then reported with the worst month and
drop, the gold 2013-15 bear years separately, and trades per month.
A watch item only, never a pass, if the 28 as a group do NOT beat the other entries before 2017.

## Result (2026-11-28, `results/deep_history.txt`)
Only 1 of 28 passes both eras: USDJPY 1-hour Keltner(50, 2.5 ATR) breakout, longs (2011-16: 364 trades +0.317R t 2.3;
2017-26: 620 trades +0.167R t 1.9; 2011-26 t 3.0, about $12 a month at $10 risk) - it rides the yen's two long falls
(2012-15, 2021-24), so it is a WATCH item, not a strategy to trust. All 18 gold rules: 2013-16 average about -0.05R
(gold's 2013-15 fall and 2016 range); the live bot's own rule made +0.04R a trade in 2013-16 vs +0.35R in 2017-26.
Control: the 28 averaged +0.013R before 2017 vs -0.054R for the other entries (weak carry-over).
