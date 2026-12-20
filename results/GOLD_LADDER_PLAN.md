# Gold breakout ladder (written 2026-11-28, before any result)

Why: on gold only momentum has held up (the 360-hour breakout in `config.yaml` passes; every dip / fade / bounce rule
fails, incl. the Gold Trend Rider today). The breakout trades only a few times a month. Running the same rule on several
channel lengths at once ("rungs") could add trades and money while staying on the side of the market that works.

## Rule (exactly the bot's `trend_donchian`, only the channel length changes)
1-hour bars on XM server time. Long when the close breaks above the highest high of the previous L bars, the previous
close was still inside the channel (fresh break), and the close is above EMA(400). Entry at the next bar's open (ask).
Stop 3 x ATR(14), target 5 x ATR(14). Entries only for signal bars between 09:00 and 23:00 server time; 3-bar cooldown
after an exit; no new entries after Friday 21:00 server time (open trades are held over the weekend, as the live bot does). Longs only. One position per rung; different rungs
are independent trades (they may be open together). Costs: recorded spread at entry, XM gold long swap for every server
midnight held (Wednesday night x3). R = profit / the 3-ATR stop distance.

## Rungs and ladders
Rungs L = 60, 120, 240, 360 (the live bot), 480 hours.
Ladders: A {360} (today's bot), B {240, 360}, C {120, 240, 360}, D {60, 120, 240, 360}, E {120, 240, 360, 480}.
Choice: the ladder with the best per-day luck score on BUILD 2017-22.

## Gates
- Each NEW rung (60, 120, 240, 480) alone: positive in BUILD 2017-22, CHECK 2023-24 and EXAM 2025-26, and better than
  random long entries above EMA(400) with the same exits in each period (gold rose ~3x over 2017-26, so plain longs win).
- The chosen ladder: BUILD t >= 3 and >= 4 of 6 years up; CHECK and EXAM positive (EXAM t >= 1.5); positive with double
  spread; more money per month than ladder A with a worst month no deeper than 2x ladder A's.
Note: the 360 rung was tuned in earlier rounds on data that overlaps these years, so ladder A is a reference, not a test.

Amendment (2026-11-28, before the corrected run): the first run closed every trade at Friday 21:00; the live bot only stops NEW
entries then (bot/backtest.py in_session) and holds open trades over the weekend. The rule above is corrected to match.

Amendment (2026-11-28, before re-running): the first run charged today's gold swap (-$0.79/oz a night, quoted at ~$4,070 gold)
in every year. The live bot's backtester scales it to the price at the time (config.yaml swap_ref_price 4070), so 2017-19
nights cost ~1/3 as much. Re-run with the same scaling; nothing else changes.

## Result (corrected run: weekend holds as live, swap scaled to price; `results/gold_ladder.txt`): ladder FAILS, 240h rung = watch
| Rung | Trades/month | Avg R | t | Build / Check / Exam | Random longs (B / C / E) | Double spread |
|---|---|---|---|---|---|---|
| 60h | 3.5 | +0.061 | 0.9 | -0.058 / +0.077 / +0.384 | -0.049 / -0.035 / +0.149 | +0.018 |
| 120h | 2.8 | +0.080 | 1.1 | -0.082 / +0.375 / +0.226 | -0.019 / +0.156 / +0.095 | +0.040 |
| 240h | 2.4 | +0.157 | 1.8 | +0.049 / +0.289 / +0.289 | -0.039 / +0.052 / +0.095 | +0.134 (new-rung gate PASSES) |
| 360h (live bot) | 2.3 | +0.227 | 2.3 | +0.085 / +0.292 / +0.484 | +0.016 / +0.039 / +0.048 | +0.218 |
| 480h | 2.3 | +0.171 | 1.6 | -0.016 / +0.183 / +0.581 | +0.024 / +0.137 / -0.024 | +0.155 |
Ladders on BUILD: A {360} t 0.6 (chosen), B {240,360} t 0.6, C t 0.0, D t -0.2, E t 0.0 -> the chosen ladder is today's bot,
so the ladder adds nothing by the plan's rule (and A's BUILD t 0.6 < 3). Shorter channels mostly lose in 2017-22.
Watch: ladder B (add a 240h rung) roughly doubles the money ($7.1 vs $3.8 a month at $10 a trade, worst month -$55 vs -$32),
check +0.290 / exam +0.378, and the 240h rung alone beats random longs in every period; but its 2017-22 edge is thin.
Side finding: my rebuild of the live 360h rule is weaker in 2017-22 (+0.085R) than the bot's own backtester run fresh today
(`main.py backtest`, swaps on: build +0.247R / check +0.435R / exam +0.541R; 2017 +0.05, 2018 +0.16, 2019 +0.28, 2020 +1.44,
2021 -0.11, 2022 -0.30). The bot backtester stays the reference for the income system, but the gold leg's 2017-22 profit is
concentrated in 2019-20 and the gap between the two engines (bar source, spread model, fewer bot trades) is not resolved.
