# Tailored-from-scratch strategy: fit the past as hard as possible, then face unseen data (written 2026-11-28, before any result)

User: "create a strategy from scratch and tailor it to work in the past, for the 7 FX majors, gold, BTC and the indices."
Tailoring always works on the past (with enough tries something looks great); the only question is whether it keeps
working on data it never saw. So: fit freely on 2017-2024, then run the tailored rules unchanged on 2025-2026 once.

## Data
The 30-minute bars and facts of `results/ML_WALKFORWARD_PLAN.md` (`data/ml/bars.pkl`): EURUSD, GBPUSD, USDJPY, USDCHF,
USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, US500Cash, US100Cash (+ ETHUSD, US30Cash, GER40Cash as extra indices / crypto),
decision bars 03:00-16:00 NY, every trade flat by 17:00 NY (no swap). 25 facts (moves over 1-48 bars, distance to open /
yesterday's high and low, position in the day, z-score, RSI(2), RSI(14), volatility ratio, volume, spread / ATR, hour,
weekday, S&P / dollar / gold / BTC moves).

## Rule miner
Each fact is cut into 5 equal-count bins (cut points from 2017-2024). A rule = one bin of one fact, or one bin of fact A
AND one bin of fact B (25 + 300 pairs x 25 cells), x long / short, x hold 1 / 2 / 4 hours: about 46,000 rules per market.
Net result per trade = the move from the next bar's open to the exit close, in ATR units, minus the recorded spread / ATR;
R = net / 1.5 (as if sized with a 1.5-ATR stop).

## Tailoring (2017-2024 only)
Per market keep the rule with the highest luck score over 2017-2024 (at least 300 trades), and a "top 5" strategy = the 5
best rules of that market traded together. Trades never overlap within a rule (a new signal waits for the last exit).

## The test (once)
Run the tailored rules, unchanged, on 2025-01 -> 2026-11. Report past vs unseen per market and for all markets together,
and money per month on $500 at 2% ($10 a trade). It "works" if the unseen result is positive with t >= 2 and at least half
the months up. Expected (the honest prior): the past will look excellent and the unseen period will shrink to about zero.

## Result (2026-11-28, `tools/tailor.py` -> `results/tailor/report.txt`)
All markets, top-5 tailored rules each:
- PAST 2017-24 (fitted): 228 trades a month, +0.104R, t 6.7, 80% of months up, ~$239 a month on $500 at $10 a trade.
- UNSEEN 2025-26: 236 trades a month, +0.019R, t 0.6, 57% of months up, ~$46 a month, worst month -$487.
The tailoring did what tailoring does: an excellent past that shrinks to about nothing on new data. FX, gold and crypto
rules all lost or went flat on 2025-26 (e.g. GBPUSD -0.22R, USDCAD -0.15R, ETH -0.18R).
One exception: US500, top 5 rules (all LONG, 4-hour hold: Mondays under 3 conditions, and late morning 08:00-13:00 NY when
volatility is low or price is far above yesterday's low): past +0.157R (t 3.3), UNSEEN +0.252R (t 2.3, 78% of months up,
~25 trades a month); a plain "always long 4 hours" baseline is ~0 in both periods. The same 5 rules on other indices,
unseen: US100 +0.219R (t 2.0), US30 +0.130R (t 1.1), GER40 +0.186R (t 2.2).
Caution: this was picked after seeing 28 unseen results (about 0.3 would pass by luck), and the US indices move together,
so the other indices are not independent proof. Status: WATCH item (Monday / late-morning long on US indices); needs a
forward demo test before it can count.
