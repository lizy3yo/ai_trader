# Round 35 plan (written 2026-12-01, before any result): storm-timed breakout, but only on the side of the bigger trend

Round 31: the timing model knows WHEN a fast 1-ATR move is likely, but a straddle (both sides) lost because price often
fills one side and then runs the other way. The bigger trend gives a small hint about direction (rounds 22-30: trend /
drift is the one directional edge that keeps showing up on gold and crypto). Idea: in storm hours, place only the order
on the trend's side. Own design, no questions.
Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, NY time).
Storm hours: round 31 timing score; **S10** = the model's top-tenth hours (round 31 flags, cut-off from its training
years), **S30** = the market's top 30% (cut-off from earlier years, as round 32).
Trend side: **EMA** = hourly close above the daily EMA(50) of earlier days -> buy side only (below -> sell side only);
**MOM** = 20-day change up -> buy side (down -> sell side).

## Rule
At a storm hour close: buy stop 0.25 x daily ATR above the close (sell stop 0.25 ATR below in a downtrend), valid 2 hours;
stop one spread beyond 0.25 ATR on the other side of the close (risk about 0.5 ATR); target 1 ATR from the fill (about 2R);
24-hour limit. Fills: stop entries when the bid crosses, longs pay the ask. One trade at a time per market.
Candidates: 2 storm levels x 2 trend sides x 3 groups (FX, GOLD, CRYPTO) = 12. Shown for comparison: the same trend-side
order at ALL hours.

## Pass (each candidate) - as rounds 30-31
1. 2023-24: >= 50 trades, average >= +0.05R, monthly t >= 2.0, more than half of the group's markets positive, beats >= 95%
   of 200 random-timing draws (same market, same side, same order on a random day within +-60 days at the same clock
   time), > 0 at 1.5 x today's spread, and better than the ALL-hours version.
2. 2025-26: average > 0, $/month > 0, > 0 at 1.5 x spread.
Lot-size check for any pass. Tool: `tools/round35.py` -> `results/round35/results.txt`.

## Result (2026-12-01, `results/round35/results.txt`): 0 of 12 pass
Trend-side orders in storm hours lose on FX (-0.07 to -0.12R a trade, both unseen periods) and are ~0 to small plus on
gold and crypto. Closest: crypto top-tenth storm hours, EMA side - 2023-24 +0.10R, $62/month, t 1.60, beats random 93%;
2025-26 +0.01R, $6/month -> fail. Gold 2025-26 +0.09 to +0.15R is the gold rally (the same order at ALL hours made
+0.09 to +0.12R). Status: FAILED. No bot written, live bots NOT changed.
