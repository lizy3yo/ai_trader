# The exact S&P RSI(2) dip-buyer on 1-hour and 4-hour charts, 11 markets (written 2026-11-28, before any result)

User: "the S&P 500 RSI(2) dip-buyer only works on a higher timeframe - has it been tested on a lower timeframe, with the
7 FX majors, gold, BTC and the indices?" The round 3/4 searches tested an RSI(2) fade on 5-min to 4-hour bars, but a
different version (trend filter, exit at RSI 50, both sides). This runs the passed rule exactly as the live bot
(`config_us500_rsi2.yaml`), only the bar size and market change.

## Rule (unchanged)
Longs only, no trend filter. Signal on the closed bar: RSI(2) < 15 -> buy at the next bar's open (ask). Exit at the next
bar's open after a close above the 3-bar average, or RSI(2) > 70, or after 10 bars. Disaster stop 3 x ATR(14), checked on
each bar's low (stop first). One position at a time. R = profit / the 3-ATR stop distance (what 2% sizing risks).
Costs: XM recorded spread at the entry minute; XM's current overnight swap for every 17:00 NY rollover held
(FX / gold triple on Wednesday, indices triple on Friday, BTC every night incl. weekends).

## Markets and bars
EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, US500Cash, US100Cash. Bars built from XM 1-minute
data on server time: 1-hour and 4-hour (the test), daily (the control: US500 daily should look like the passed bot).

## Pass (per market and bar size; nothing is chosen, so there is nothing to tune)
Positive average in BUILD 2017-22, CHECK 2023-24 and EXAM 2025-26; per-day luck score over 2017-26 >= 3; still positive
with double spread. 22 tries (11 markets x 1h / 4h): about 0-1 would clear t 3 by luck alone.

## Result (2026-11-28, `tools/rsi2_lower_tf.py` -> `results/rsi2_lower_tf.txt`): 0 of 22 pass
1-hour: every market loses in every period (-0.02R to -0.20R a trade, 40-56 trades a month, wins 43-61%).
4-hour: every market <= 0 (best US500 +0.002R, t 0.2; US100 -0.012R; FX -0.015 to -0.058R; gold -0.037R; BTC -0.121R).
Daily (control): US500 +0.056R (t 2.0; build +0.027, check +0.086, exam +0.102), US100 +0.061R (t 2.2), both positive in
every period and with double spread: the rule works on the daily S&P / Nasdaq only, as found before. FX, gold and BTC
lose on every bar size.
Why: on small bars a dip is just noise that keeps going as often as it bounces, so the many small trades pay the spread
for nothing; the daily dip in a US index is the only one where buyers reliably step in.
