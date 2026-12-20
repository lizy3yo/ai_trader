# Round 100 plan (written 2026-12-08, before any result of this round): the user's trend / pullback / entry rules

The user's own rule set (pasted in chat, 2026-12-08), coded as literally as possible. Where the text leaves a gap, the
choice is written here before any result and is not tuned afterwards.

## Trend (swing points = 3-bar fractals: a high with 3 lower highs on each side; known 3 bars later)
- Up trend: as long as no close breaks the latest swing low (support), look for buy pullbacks.
- Support broken -> no trend. A down trend starts only after a 1-2-3 move: point 1 a swing high, point 2 a swing low,
  point 3 a LOWER swing high (formed after the break), then a close below point 2.
- If that does not happen, an up trend starts again only after a bullish 1-2-3: swing low, swing high, HIGHER swing
  low, then a close above the point-2 high (= breaking resistance). Down trend is the mirror (resistance = latest
  swing high).

## Pullback (buy side; sell side is the mirror)
- Starts at the highest high since the trend started / since the last new high. The pullback low is the lowest low
  since then; the low candle has tested (gone below) the previous candle's low.
- More than 3 candles between the high candle and the low candle (not counting either).
- It must not close below support (else the trend is broken). One trade per pullback; a new high starts a new one.

## Entries (signal at the candle's close, buy at the next candle's open)
- E1 close above: the candle closes above the previous candle's BODY (max of open / close).
- E1+ improved: the same candle also first retests the previous candle's low (its low is below the previous low).
- E2 engulfing: the candle engulfs the previous candle wick to wick (low below its low) and closes above its HIGH
  (not just its body); bullish candle.
- E3 double bottom: first bottom B1 = the pullback low (it moves if a candle BODY closes below B1's low; wicks below
  are allowed). Second bottom B2 more than 5 bars after B1, with a bounce in between of at least 0.5 ATR above B1.
  Base: B2's low comes back within 0.25 ATR of B1's low. Entry: a LATER candle (never the retest candle itself, within
  5 bars of it) closes above the previous candle's body.
- E3+ improved: B2 must actually retest B1's lowest point (low <= B1's low, by wick or body), bodies still not
  closing below it.

## Stop, exits, sizing (not given by the user; fixed here)
Stop 0.1 ATR(14) beyond the pullback low (double bottom: beyond the lower of B1 / B2). Exits: 1R, 2R, 3R target (out
after 100 bars), or RIDE = hold until the trend rule says the trend is over (close beyond support / resistance), next
open. Trades with a stop closer than 3 spreads are skipped. One trade at a time per market and version.
Bars: 15-minute, 1-hour, 4-hour (from minute data, New York clock). Markets: GOLD, 7 FX majors, BTCUSD, ETHUSD; groups
FX / GOLD / CRYPTO. Tries: 5 entries x 4 exits x 3 bar sizes = 60 per group, 180 in all.
Costs: today's XM spread (round 27 "today"), also 1.5 x spread; swaps; stops / targets on the minute path.
$ = R x $33 a trade (x 0.30 for the $500 x 2% account).

## Works if (same gate as round 99)
BUILD 2017-22: n >= 100, average R > 0, t >= 2; CHECK 2023-24 > 0; EXAM 2025-26 > 0; > 0 at 1.5 x spread in all three;
beats random entries (same side, stop in ATR units, target, hold; random bar +-60 days; 200 draws) >= 90% in BUILD and
in CHECK + EXAM. Crypto passes must also add money on top of the Keltner bots (round 99b test).
Tool: `tools/round100.py` -> `results/round100/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-08, `results/round100/results.txt`): FAILED - 0 of 180 pass
- Coding check: recent GOLD 1h signals were checked candle by candle (`results/round100/examples.txt`). Example: the
  18 Sep 2026 double-bottom buy matches the rules.
- **0 of 180 pass the gate** (no random or Keltner test needed). Positive in all three periods: FX 0 of 60, gold 2,
  crypto 2.
- Every entry type loses about $5-7 a trade at $33 (E1 -$6.32 / -$6.64 / -$7.17; double bottom E3 -$4.87 / -$7.21 /
  -$6.19); win rate 28-29%. Every market loses on average: FX -$4 to -$12 a trade, BTC / ETH -$3 to -$8, gold -$3 /
  -$2.55 / +$1.87.
- Not just costs: with the spread removed (estimated from the 1x / 1.5x runs) most bar sizes are still at or below 0.
  Exceptions are gold 15m (+0.05R, about +$1.50 a trade) and some crypto, but none of them holds up in every period.
- Closest: crypto 1h E1 + ride the trend, $9.77 / $2.36 / $1.50 a trade, t 1.9 / 0.4 / 0.2; below 0 at 1.5 x spread in
  2025-26. FX 15m loses about -$9 a trade, 10,000 trades a year across the 7 pairs.
Status: FAILED (backtest). Live bots untouched. `results/round100/trades.pkl` must not be committed.
