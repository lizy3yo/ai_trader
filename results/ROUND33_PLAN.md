# Round 33 plan (written 2026-12-01, before any result): fade small stretches when the model says "no storm"

Rounds 31-32: the timing model really does know when a big move is coming (and when it is NOT). Every earlier intraday
mean-reversion test (Bollinger, RSI, VWAP bands, round numbers) faded stretches at any hour and lost, mostly to the
breakouts it stood in front of. Idea: fade only in hours the model calls the calmest - no big move expected, so a
stretch away from the average should come back. Own design, no questions.
Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, NY time).
Calm score: round 31 timing model (`results/round31/scores.pkl`, TIMING), learnt on 2017-22 for 2023-24 and on 2017-24 for
2025-26; "calm hour" = score in the market's lowest 30% of earlier-year hours (2017-22 cut-off for 2023-24, 2017-24 for
2025-26; 2017-22 itself uses in-sample scores, reference only).

## Rule
At an hour close, z = (close - 20-hour average) / 20-hour standard deviation of hourly closes.
- **Z2**: z >= +2 sell, z <= -2 buy. **Z15**: same at 1.5.
Entry at the next minute's open (buy at the ask, sell at the bid). Target = the 20-hour average at the decision (fixed
price); stop 0.5 x daily ATR from the entry; exit at market after 8 hours. Skip if the target is under 3 spreads away or
already passed at entry. One trade at a time per market. R = profit / (0.5 ATR); $ = R x $33. Swaps and today's spreads
as usual; stop wins ties.
Candidates: CALM hours only, 2 levels x 3 groups (FX, GOLD, CRYPTO) = 6. Shown for comparison: the same rule at ALL hours
and in STORM hours (top 30%).

## Pass (each candidate)
1. 2023-24: >= 50 trades, average >= +0.05R, monthly t >= 2.0, more than half of the group's markets positive, beats >= 95%
   of 200 random-timing draws (same market, same side, random day within +-60 days at the same clock time, same target
   distance in ATR, same stop, same 8 hours), > 0 at 1.5 x today's spread, and better average than the ALL-hours version.
2. 2025-26: average > 0, $/month > 0, > 0 at 1.5 x spread.
Lot-size check for any pass. Tool: `tools/round33.py` -> `results/round33/results.txt`.

## Result (2026-12-01, `results/round33/results.txt`): 0 of 6 pass
Calm hours do make the fade lose LESS (crypto 2023-24: -0.07 to -0.09R vs -0.12 to -0.13R at all hours; storm hours worst),
but it still loses everywhere on the unseen years: FX -0.06 to -0.09R a trade (-$84 to -$270 a month), gold -0.01 to
-0.06R, crypto -0.04 to -0.09R; win rates 42-57% with average wins of only +0.25 to +0.40R (the move back to the average is
small vs the 0.5-ATR stop and the spread). Never better than random timing in 2023-24 (20-74%). Status: FAILED.
No bot written, live bots NOT changed.
