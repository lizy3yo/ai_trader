# Round 58 plan (written 2026-12-01, before any result): buy 30-minute dips inside a running 4-hour crypto uptrend

The second leg buys strength once a crypto up-move is proven. The mirror idea: while the proven move is running (the
live 4-hour Keltner breakout trade is open), buy the short 30-minute dips, which gives a better price and day-trade
length holds. Plain moving-average pullbacks failed on their own (failed families), and a pullback ENTRY for the 4-hour
breakout itself failed (round 11) - this is different: the 4-hour trade is already on, and the dip is bought on the
30-minute chart. Own design, no questions. BTCUSD + ETHUSD pooled, long only, New-York-clock bars, today's XM costs.

## Context: the live 4-hour rule's trade is open
4-hour close crosses above EMA24 + 2 ATR24 -> base trade from the next open until the next open after a 4-hour close
below EMA24 (or its 3-ATR stop). Known in real time (only past closes are used).

## Candidates (3), all on 30-minute bars while the 4-hour trade is open, one position at a time
- DIP-HOLD: a 30-minute close crosses below its EMA24 -> buy the next bar's open; stop 3 x ATR24(30-minute); hold until the
  4-hour trade ends (or the stop).
- DIP-BOUNCE: same entry; exit at the next open after a 30-minute close >= its EMA24 + 2 ATR (the push resumes), or when
  the 4-hour trade ends, or the stop.
- DEEP-DIP-BOUNCE: entry only when the 30-minute close crosses below EMA24 - 1 ATR (a deeper dip); exits as DIP-BOUNCE.
1R = the 3-ATR (30-minute) stop; $ = R x $33.

## Pass (each candidate) - as round 53
1. BUILD 2017-22: >= 50 trades, average >= +0.10R, monthly t >= 2.0, >= 4 of 6 years up, both coins positive, beats >= 95%
   of 200 random-timing draws.
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Also shown: monthly correlation with the live-rule 4-hour Keltner trades and with the 30-minute second leg (round 53).
Tool: `tools/round58.py` -> `results/round58/results.txt`.

## Result (2026-12-01, `results/round58/results.txt`): 1 of 3 passes on paper - not a usable new bot
| Candidate | 2017-22 | 2023-24 | 2025-26 | Beats random |
|---|---|---|---|---|
| DIP-HOLD (buy the 30-minute dip, hold to the 4-hour exit) | 310 trades, +1.08R, $154/mo, t 3.34 | +0.64R, $119/mo | +0.02R, **$4/mo** (t 0.07) | 100% |
| DIP-BOUNCE (exit on the next push) | 834, +0.06R, $23/mo, t 1.52 | +0.02R, $8/mo | -0.16R, **-$63/mo** | 94% |
| DEEP-DIP-BOUNCE | 618, +0.10R, $29/mo, t 1.87 | +0.04R, $16/mo | -0.11R, -$36/mo | 96% |
- DIP-HOLD technically clears every gate, but (1) in 2025-26 it made only $4 a month (ETH lost $27 a month), (2) it is the
  live 4-hour trade bought a second time (monthly correlation 0.82-0.96), and (3) its result depends on today's low crypto
  swaps: at XM's old swaps it LOST in 2017-22 (-0.21R), because a small 30-minute stop held for days makes swaps large.
- Quick dip-and-bounce trades (true day trades) lose: buying the dip inside a crypto uptrend does not pay for the spread.
Status: DIP-HOLD = watch only (passes on paper, no money in 2025-26, swap-sensitive); bounce versions FAILED.
Live bots NOT changed.
