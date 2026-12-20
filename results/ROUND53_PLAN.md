# Round 53 plan (written 2026-12-01, before any result): the crypto second leg at day-trading speed, and a third leg

The crypto second leg (rounds 26 / 51) passes on 2- to 8-hour bars. The user prefers day trading. Two questions:
(a) does it still work on 1-hour and 30-minute bars (more trades, shorter holds - but XM's crypto spread is ~0.27% a
round trip, which killed 1-hour crypto trades before, round 14)? (b) does a THIRD leg (join once the breakout is
already +4 ATR) still pay, or is the move used up? Own design, no questions. BTCUSD + ETHUSD pooled, long only, XM minute
data, New-York-clock bars, today's XM costs and swaps.

## Candidates (4)
- SECOND-1H: round 51 rule on 1-hour bars (EMA24 + 2 ATR24 close-cross base; add after a close >= base entry + 2 ATR;
  own 3-ATR stop; exit with the base trade).
- SECOND-30M: same on 30-minute bars.
- THIRD-2H: on 2-hour bars, the first close >= base entry + 4 ATR(at the base signal) while the base trade is open ->
  enter next bar, own 3-ATR stop, exit with the base trade. Only these third-leg trades are scored.
- THIRD-4H: same on 4-hour bars.
1R = the leg's own 3-ATR stop; $ = R x $33.

## Pass (each candidate) - as round 51
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both coins positive, beats >= 95%
   of 200 random-timing draws.
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round53.py` -> `results/round53/results.txt`.

## Result (2026-12-01, `results/round53/results.txt`): 4 of 4 pass - the second leg works down to 30-minute bars
| Candidate | 2017-22 | 2023-24 | 2025-26 | Beats random | 1.5 x spread |
|---|---|---|---|---|---|
| SECOND-30M | 661 trades, +0.36R, $108/mo, t 3.83 | 286, +0.13R, $53/mo | 240, +0.18R, $61/mo | 100% | +0.33 / +0.09R |
| SECOND-1H | 387, +0.48R, $85/mo, t 4.18 | 156, +0.21R, $45/mo | 131, +0.21R, $40/mo | 100% | +0.47 / +0.18R |
| THIRD-2H (join at +4 ATR) | 148, +0.77R, $52/mo, t 3.48 | 52, +0.73R, $52/mo | 32, +0.57R, $26/mo | 100% | +0.77 / +0.65R |
| THIRD-4H | 82, +1.24R, $46/mo, t 3.09 | 29, +1.24R, $49/mo | 18, +0.77R, $20/mo | 100% | +1.24 / +1.18R |
- Worst drops at $33 a trade: 30-minute -$393 / -$533 / -$871; 1-hour -$447 / -$337 / -$540.
- Day-trading speed: the 30-minute version holds a median 11 hours (86% of trades closed within 24 hours); 1-hour 22 hours.
- Less tied to the live crypto bots than the 2-hour version: monthly correlation with the live-rule 4-hour Keltner 0.51 /
  0.64 / 0.77 (30-minute) vs 0.79-0.94 (2-hour). Together with the 4-hour Keltner: $197 / $130 / $74 a month, worst
  month-end drop -$386 / -$527 / -$1,092.
- Lot check (2025-26, $33 a trade): 30-minute BTC 0.01 lot risks ~$11 (max $30), ETH ~$0.50 - all placeable at $1,650;
  1-hour BTC ~$15 (max $35, 99%). THIRD-4H BTC ~$31 (max $45, only 70% placeable).
- The third leg still pays (a move that already ran 4 ATR keeps running often enough), but it is nearly the same money
  as the 2-hour second leg (correlation 0.91-0.97).
- Caveat: in 2025-26 the 30-minute version's t is only 1.04 (positive but not proven on its own); ETH lost a little in
  2023-24 on the 30-minute and 1-hour versions.
Status: PASS (4 of 4). Best new candidate for the user's day-trading preference: "crypto second leg, 30-minute" -
demo bot needs the user's go-ahead; no bot written, live bots NOT changed.
