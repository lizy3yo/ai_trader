# Round 34 plan (written 2026-12-01, before any result): leave a trend trade when the market is predicted to go quiet

The user asked for a way to "predict when to stop". Round 30: direction-based exits are a coin flip. Rounds 31-33: what IS
predictable is quiet vs storm. Trends often end by going quiet (the move stalls, then drifts back). Idea: while in a
trend trade, if the timing model says the coming hours are the calmest kind, take the money (or protect it). Own design.
Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD. Calm = round 31 timing score in the
market's lowest 30% of earlier-year hours (2017-22 cut-off for 2023-24, 2017-24 for 2025-26).

## Trend systems (entries exactly as round 32, both directions, one position per market)
KELTNER-4H (crypto bots' rule: EMA24 +- 2 ATR breakout, exit at the next open after a close back through the middle,
3-ATR stop) and DONCHIAN-1H (gold bot's rule: 360-bar breakout above / below EMA400, stop 3 ATR(14), target 5 ATR(14)).
1R = the 3-ATR stop distance. The exit change does not add or remove entries (same trades, paired comparison).

## New exits (checked at every hour close while the trade is open; acting at the next minute's open)
- **CALM-TAKE**: calm hour and the open profit is at least +1R -> close.
- **CALM-OUT**: calm hour, trade at least 4 hours old -> close (profit or not).
- **CALM-BE**: calm hour and the open profit is above 0 -> move the stop to the entry price (break-even).
The normal exits still apply. 2 systems x 3 exits = 6 candidates. Also shown: the live-bot look-alikes
(Keltner BTC + ETH longs, Donchian gold longs).

## Pass (each candidate) - in BOTH 2023-24 and 2025-26
1. Average R per trade higher than the normal exit; per-trade paired difference > 0 (2023-24 paired t >= 2.0).
2. Money at equal pain: $/month x (normal worst drop / new worst drop) >= normal $/month.
3. Step 1 also holds at 1.5 x today's spread (2023-24).
Today's XM costs, swaps per night, minute data, stop wins ties. $ = R x $33. Tool: `tools/round34.py` -> `results/round34/results.txt`.

## Result (2026-12-01, `results/round34/results.txt`): 0 of 6 pass
No calm-based exit improves the trend trades reliably on the unseen years (paired difference per trade -0.02 to +0.04R,
best t 1.39; needs 2.0). CALM-OUT cuts the worst drop a lot (Keltner 10 markets -$2,335 -> -$834 in 2023-24, -$1,266 ->
-$488 in 2025-26) and lifts $/month at equal drop (-$18 -> +$50, +$20 -> +$82), but the per-trade gain is not significant
and on the live-bot look-alikes it cost money in 2023-24 (Keltner BTC+ETH longs $77 -> $57 a month; gold $24 -> $21) while
in 2025-26 it helped crypto ($13 -> $25) but not gold ($33 -> $24). CALM-TAKE (+1R profit in a calm hour) changes nothing. Status: FAILED.
No bot written, live bots NOT changed.
