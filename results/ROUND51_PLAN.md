# Round 51 plan (written 2026-12-01, before any result): the crypto "second leg" on other bar sizes

Round 26 passed a "second leg" bot: after a crypto Keltner breakout (4-hour), buy only once that trade is 2 ATR in
profit (a bar closes >= entry + 2 ATR), with its own 3-ATR stop, and exit with the breakout trade (next open after a
close back below the middle). Round 46 showed the Keltner rule itself holds on 2- to 8-hour bars. Does the second leg?
Own design, no questions. Markets: BTCUSD, ETHUSD (XM minute data, New-York-clock bars; today's XM costs and swaps).

## Candidates (3): the second leg on 2-hour, 6-hour and 8-hour bars (4-hour shown for reference)
Base signal as round 46 (long only, EMA24 + 2 ATR close-cross); second-leg entry at the next bar's first minute after
the first bar close >= base entry + 2 x ATR(at the base signal), only while the base trade is still open; stop 3 x
ATR(at the add bar) below the second-leg entry; exit at the base trade's exit (or the second leg's own stop).
1R = the second leg's 3-ATR stop; $ = R x $33.

## Pass (each candidate) - as round 46
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both coins positive, beats >= 95%
   of 200 random-timing draws (long, same stop as a share of price, held as long, random day within +-60 days).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round51.py` -> `results/round51/results.txt`.

## Result (2026-12-01, `results/round51/results.txt`): 3 of 3 pass - the second leg is robust across bar sizes
| Bars | 2017-22 | 2023-24 | 2025-26 | Beats random |
|---|---|---|---|---|
| 2-hour | 205 trades, +0.76R, $71/mo, t 4.13 | 83, +0.55R, $63/mo | 63, +0.32R, $29/mo | 100% |
| 4-hour (round 26 bot, reference) | 117, +1.14R, $61/mo, t 3.68 | 41, +1.03R, $58/mo | 30, +0.32R, $14/mo | 100% |
| 6-hour | 91, +1.03R, $43/mo, t 3.41 | 31, +1.49R, $63/mo | 20, +0.49R, $14/mo | 97% |
| 8-hour | 69, +1.04R, $33/mo, t 2.85 | 27, +1.09R, $40/mo | 17, +0.30R, $7/mo | 96% |
- Worst drops small at $33 a trade: 2-hour -$165 / -$246 / -$416. 1.5 x spread: +0.74 / +0.57R (2-hour).
- In plain words: you cannot predict the big move (rounds 29-31), but JOINING a crypto move once it is already 2 ATR
  under way works, on every bar size from 2 to 8 hours.
- Not independent of the live crypto bots: the second leg trades happen inside Keltner trades (monthly correlation
  0.79-0.94 with the live 4-hour rule). Together (2-hour second leg + live-rule 4-hour Keltner): $160 / $140 / $41 a
  month, worst month-end drop -$316 / -$394 / -$960.
- Lot check (2025-26, $33 a trade): BTC 0.01 lot risks ~$23 (max $45), ETH ~$2 - all trades placeable at $1,650.
Status: PASS (all gates, lot size OK). Candidate for a demo bot ("crypto second leg, 2-hour") - needs the user's go-ahead;
no bot written, live bots NOT changed.
