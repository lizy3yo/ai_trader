# Round 56 plan (written 2026-12-01, before any result): the second leg with other breakout signals

The crypto second leg (rounds 26, 51, 53-55) joins a Keltner breakout once it is +2 ATR in profit. Is the edge in
"joining a move that is already under way", or is it special to the Keltner signal? Swap the base breakout for three
other common breakout signals and keep everything else. Own design, no questions. BTCUSD + ETHUSD pooled, long only,
New-York-clock bars (30-minute and 2-hour), today's XM costs and swaps.

## Bases (all exit at the next open after a close below EMA24, or the base's 3-ATR stop, as the Keltner base)
- DONCHIAN: close above the highest high of the previous 20 bars, and above EMA24.
- BOLLINGER: close crosses above the 24-bar average + 2 standard deviations of closes.
- MOMENTUM: close >= the close 12 bars earlier + 3 x ATR24 (first bar that does so after it was not).
Second leg: the first close >= base entry + 2 x ATR24(at the base signal) while the base trade is open -> enter at the
next bar's first minute; stop 3 x ATR(at that bar); exit with the base trade. 1R = that stop; $ = R x $33.

## Candidates (6): each base on 30-minute and 2-hour bars
## Pass (each candidate) - as round 51 / 53
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both coins positive, beats >= 95%
   of 200 random-timing draws.
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Also shown: monthly correlation with the Keltner second leg on the same bar size (round 53 / 51) - a new base is only
useful as a separate bot if it trades different moves.
Tool: `tools/round56.py` -> `results/round56/results.txt`.

## Result (2026-12-01, `results/round56/results.txt`): 6 of 6 pass - but they are the same trades as the Keltner second leg
| Base | 30-minute: 2017-22 / 2023-24 / 2025-26 $/mo | 2-hour: 2017-22 / 2023-24 / 2025-26 $/mo | corr with Keltner second leg |
|---|---|---|---|
| Donchian 20-bar high | +121 (t 3.83) / +61 / +44 | +81 (t 4.23) / +67 / +1 | 0.89-0.98 |
| Bollinger 24 / 2 | +133 (t 3.99) / +49 / +49 | +83 (t 4.16) / +65 / +10 | 0.89-0.98 |
| 12-bar momentum +3 ATR | +108 (t 4.01) / +46 / +51 | +84 (t 5.11) / +57 / +19 | 0.93-0.99 |
- All beat random 100% and survive 1.5 x spread. Worst drops at $33 a trade up to -$1,070 (Donchian 30-minute, 2025-26).
- In plain words: it does not matter HOW the first breakout is spotted - joining a crypto up-move once it is 2 ATR
  under way works with every common breakout signal. That makes the idea more believable, but these versions trade
  the same moves (monthly correlation 0.89-0.99) and none beats the Keltner version in 2025-26 ($61 / $29 a month).
Status: PASS (6 of 6) as confirmation only - no new separate money. Live bots NOT changed.
