# Round 118 plan (written 2026-12-22, before any result of this round): the ICT / SMC chart (order block + inducement + BOS)

User sent a Facebook chart (NZDUSD 4h, "Learn ICT and SMC", three winning sells) and asked to code that exact setup. Order blocks / SMC failed in rounds 21-24;
new here: 1h / 4h / daily bars, today's XM costs, inducement on / off, the chart's own target (the BOS low), and random limit orders as the control.

## What the chart shows (read off its price labels)
1. Sell 0.55219, stop 0.55359, target 0.54797 (3.0R): price pokes above an old high ("Liquidity") and falls back. Target = support below.
2. Sell 0.55013, stop 0.55145, target 0.54340 (5.1R): price returns to the "Order Block". Target = the low of the move ("BOS").
3. Sell 0.54384, stop 0.54511, target 0.53609 (6.1R): same, after taking a small high on the way ("Idm" = inducement).

## The rules (sells; buys are the mirror image). Everything uses closed bars only
- Swing high / low: highest / lowest of N bars each side (N = 2 or 5), known N bars later.
- BOS at bar k: close below the last known swing low (each swing breaks once).
- Order block: the last up candle at or before the highest bar between that swing low and k (up to 5 bars back, else the highest bar itself). Zone = that candle's low up to the
  higher of its high and the move's high. The zone must be above the close of k. Used once: first touch only, within 60 bars of the BOS.
- Inducement filter: off, or on = after the move's lowest bar a small swing high (2 bars each side) formed and was confirmed below the zone before the touch.
- Entry: limit at the zone's near edge / limit at its middle / confirmation (within 3 bars after the touch bar, or on it, a down candle closes back below the zone -> sell at the next open;
  cancelled if a bar closes above the zone).
- Stop: 0.1 ATR above the zone (confirmation: above the highest price since the touch too), at least 0.3 ATR away.
- Target: the move's low before the touch (as drawn), or 3R. If the drawn target is under 1.5R away, no trade.
- Trend filter: none, or sells only below EMA200 at bar k.
- Sweep entry (chart trade 1): a bar goes above the last known swing high but closes back below it -> sell the next open, stop 0.1 ATR above that bar's high, target = lowest low since that
  swing high, or 3R; same N and trend filter.
- One trade at a time per market and setting, taken in the order they FILL. Stop from the fill minute, stop wins ties, swaps included.
Grid per group (FX / gold / crypto): order block 3 bar sizes x 2 N x 2 inducement x 3 entries x 2 targets x 2 trend = 144; sweep 3 x 2 x 2 x 2 = 24. Total 168 x 3 = 504 tries.
About 5 reach t >= 2 by luck.
## Pass
2017-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread. Then beat >= 90% of 20 random runs in every period (each trade moved to a random bar, same side,
trend filter, stop in ATR and target in R; limit trades use a random limit order the same distance from the close). Then it must add money to the bots we have (crypto Keltner, gold trend; FX against
both) in all three periods at the same worst drop. Built for demo only if everything passes. Also shown: NZDUSD 4h alone, and what the rules did on the chart's own dates.
Tool: `tools/round118.py` -> `results/round118/results.txt`.

## Added after the main run (0 of 501 passed), before these numbers: random entries and the opposite trade
- Random: do the block trades (N2, no filters, 3R) do better or worse than random entries of the same shape? 5 random runs, up to 300 trades per market and setting.
- Opposite ("fade"): whenever the setup would sell, buy at the next minute's open instead, with the old target as the stop and the old stop as the target (all 504 settings). Same gate as above.
  This idea came from seeing the losses, so a pass would only be a watch item until the random and money tests are done.
Tool: `results/round118/extra.py` -> `results/round118/extra.txt`.

## Added after the opposite trade passed (3 of 503), before these numbers: tougher checks
The three were picked after about 1,000 tries, so each must also survive, with the rule written the way a bot would run it (every zone touch counts; one trade at a time by the
opposite trade's OWN exits, not the original sell's):
1. Own-exit version still passes the first gate (n, t >= 2 in 2017-22, all periods > 0, 1.5x spread) and still adds money to our bot in all three periods.
2. Neighbours, one change at a time (zone life 30 / 120 bars, stop buffer 0 / 0.3 ATR, minimum target 1R / 2R, swing size 2 / 3 / 5, edge <-> middle, drawn low <-> 3R): >= 80% positive in all periods.
3. Entering 15 and 60 minutes late still positive in all periods.
4. Buys and sells both positive over all years; for crypto both coins positive; >= 7 of the 10 years up.
All four must hold. A survivor is offered as a DEMO bot, not built without the user's go-ahead. Tool: `results/round118/robust.py` -> `results/round118/robust.txt`.

## Result (2026-12-22, `results/round118/`): FAILED, nothing built
- **The chart's setup: 501 tries with enough trades, 0 pass the gate.** All block trades together lose in FX and crypto in every period and on every bar size; FX 4h $-7.03 / -4.30 / -8.61 a trade,
  win 20%. NZDUSD 4h with the drawn target and a limit at the zone: $-9.14 / -8.64 / -21.47 a trade, win 18%; with the inducement filter $-7.27 / -20.46 / -32.24, win 14%.
- The inducement filter does not help FX ($-8.61 / -7.45 / -9.84 with, $-8.56 / -7.83 / -9.86 without). The blocks do about as well as random entries (FX 1h edge win 21% vs 21%; 4h 22% vs 23%).
- The tool did find the chart's second trade (sell 26 Nov at 0.5495-0.5503, stop 0.55124; chart 0.55013 / 0.55145), so the rules read the chart as drawn there. It did not take the chart's
  first sell (19 Nov); it bought that day and lost. Our data ends 27 Nov, before the December trade.
- Checks: 0 of 14,240 signals change when later bars are removed (3 markets); plain-loop re-pricing differs on 1 of 443 trades.
- **The opposite trade** (buy when the block says sell): 3 of 503 pass the gate, beat random (90-100%) and add money, but all fail the tougher checks. Closest: crypto daily, N2, zone middle, 3R:
  $+3.17 / +3.70 / +4.01 a trade, 85% wins, 8 of 9 years up, fine 60 minutes late, but only 6 of 8 real neighbours hold (needs 80%). (The first run said 8 of 10; two of those were no-op
  copies, since the minimum target does nothing with a fixed 3R.) About 30 trades a year, $6-13 a month at $33 a trade. WATCH, not built.
