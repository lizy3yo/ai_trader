# Round 75 plan (written 2026-12-03, before any result): the next wave after a pullback on slower crypto bars

Round 74 (choice on 2017-22 only): on crypto the best versions all used 2-hour bars, shallow pullbacks, the EMA21 ride
exit and long trades, and the 2017-22 results improved from 15 to 30 to 60 to 120 minutes. The two finalists stayed
positive in 2023-26 but too weakly (t 0.30 / 0.01). Following the 2017-22 trend only: the same round 74 wave rules on
3-, 4- and 6-hour bars. Gold is dropped (0 of 96 versions qualified, 23 of 96 positive). Own design, no questions.
BTCUSD + ETHUSD pooled, all hours, XM minute data, New-York clock, today's XM costs and swaps.

## Versions (48): bar size 180 / 240 / 360 minutes x wave size 3 / 5 ATR x pullback SHALLOW / DEEP x exits T21 / MM
x sides LONG / BOTH (round 74 definitions).
## Selection and one try: exactly as round 74 (2017-22 only: >= 100 trades, >= +0.10R, t >= 3.0, >= 4 of 6 years up,
both coins positive; top 3 by t; then random-timing >= 95%, 2023-24 average > 0 and t >= 1.0, 1.5 x spread 2017-22
and 2023-24 > 0, 2025-26 average > 0 and $/month > 0). Passing finalists: monthly correlation with the live-rule 4-hour
crypto Keltner and the 30-minute second leg, and a lot check.
Tool: `tools/round75.py` -> `results/round75/results.txt`.

## Result (2026-12-03, `results/round75/results.txt`): 1 of 3 finalists passes, but 2025-26 is weak
46 of 48 versions positive in 2017-22 (the slower bars clearly help); 3 qualified (all 3-hour bars, shallow pullback, EMA21 ride).
| Finalist (chosen on 2017-22) | 2017-22 | 2023-24 | 2025-26 | Gate |
|---|---|---|---|---|
| 3-hour, wave 5 ATR, shallow, EMA21 ride, LONG | 221 trades, +1.12R, $113/mo, t 3.29, 6 of 6 years up | +0.41R, $48/mo, t 1.11 | +0.04R, **$4/mo** | PASS |
| 3-hour, wave 3 ATR, shallow, EMA21 ride, both sides | 360, +0.62R, $102/mo, t 3.51 | +0.06R, $13/mo, t 0.29 | +0.25R, $57/mo | fail (2023-24 t) |
| 3-hour, wave 5 ATR, shallow, EMA21 ride, both sides | 377, +0.69R, $119/mo, t 3.26 | +0.21R, $45/mo, t 0.93 | +0.24R, $53/mo | fail (2023-24 t) |
- All three finalists stayed positive in BOTH unseen periods; across all 48 versions 36 were positive in 2023-24 and 26
  in 2025-26. Beats random 100%. Median hold 24-30 hours. The pass: monthly correlation with the live-rule 4-hour Keltner
  0.80 / 0.76 / 0.67 and with the 30-minute second leg 0.33 / 0.54 / 0.77; BTC 0.01 lot risks ~$15 (max $35), ETH ~$0.75.
Status: 1 PASS on the gates, but it made only $4 a month in 2025-26 - robustness check in round 76 before any bot talk.
Live bots NOT changed.
