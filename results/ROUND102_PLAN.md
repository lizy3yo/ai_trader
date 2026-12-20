# Round 102 plan (written 2026-12-08, before any result of this round): market structure + Fibonacci + S/R + candlesticks

The user: "how about a hh and ll with fib retracement, and also check the support and resistance also, with every
confluence candlestick and etc". Builds on round 101 (same structure rule, same engine). Fib zones were tested before
only inside YouTube systems and the round 74 / 77 pullback searches (gold, crypto), never with structure + S/R + candles
on the full standard universe.

## Setup (buy side; sell side is the mirror)
- Structure UP = higher high + higher low, unbroken (round 101, 3-bar fractal swings, known 3 bars later).
- Leg = from the last swing low (the higher low) to the highest high since. Leg must be >= 2 ATR(14).
- Pullback = price coming down from the leg high. Fib zones of the leg: Z1 38.2-50%, Z2 50-61.8%, Z3 61.8-78.6%.
  The zone counts as reached when a low trades into it; it fails if a candle CLOSES below the zone's bottom.
- Candle trigger (signal at the close, buy at the next open), one trade per leg / zone / trigger:
  K0 none (the first touch of the zone); K1 bullish engulfing (body engulfs the previous body, previous candle bearish);
  K2 hammer / pin bar (lower wick >= 2 x body and >= 60% of the candle); K3 close above the previous candle's high.
  K1-K3 must come after the zone was reached and before a new leg high.
- Stop 0.1 ATR below the leg's swing low (the structure low). Stops under 3 spreads are skipped.
- Exits: X1 back to the leg high (swing-high retest); X2 2R; X3 the 127.2% extension; X4 RIDE until the structure
  breaks (next open). X1-X3 out after 100 bars at most.

## Confluences (on top of every zone x candle)
F0 none; F1 support / resistance: an older swing high or low (before the leg) within 0.3 ATR of the pullback low
(old resistance turned support); F2 EMA200 side; F3 higher-timeframe structure agrees (15m->1h, 1h->4h, 4h->daily);
F4 London + New York hours (03:00-12:00 New York); F5 = F1 + F2 + F3 together.
Tries: 3 zones x 4 triggers x 6 confluences x 4 exits x 3 bar sizes (15m / 1h / 4h) = 864 per group, 2,592 in all.
With this many tries about 2-3% will look good by luck; the per-factor tables (does a zone / candle / confluence help
when everything else is pooled?) are the main read.

## Data, costs, gate (same as rounds 99-101)
GOLD, 7 FX majors, BTCUSD, ETHUSD; today's XM spread + 1.5 x check; swaps; minute-path stops. $ = R x $33 a trade
(x 0.30 for the $500 x 2% account). BUILD 2017-22: n >= 100, avg > 0, t >= 2; CHECK 2023-24 > 0; EXAM 2025-26 > 0; > 0 at
1.5 x spread in all three; beats random entries >= 90% (BUILD and CHECK + EXAM); a crypto pass must also add money on
top of the Keltner bots at equal drop in all three periods (round 99b test).
Tool: `tools/round102.py` -> `results/round102/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-09, `results/round102/results.txt`): FAILED - 0 of 2,592 pass
- Coding check: recent GOLD 1h signals checked against the candles (`results/round102/examples.txt`). Example: the
  26 Nov 2026 buy in the 61.8-78.6% zone on an engulfing candle, stop under the 3551 swing low, target the 3607 high.
- 5.8 million test trades. **Gate passes: FX 0, gold 1, crypto 1 (fewer than luck alone gives); both fail the random
  control** (72% / 84% in 2023-26). Positive in all three periods: FX 0 of 864, gold 79, crypto 43.
- Fib zones (pooled $ a trade, B / C / E): deeper = worse everywhere. FX 38.2-50% -$4.79 / -$4.85 / -$5.32 vs
  61.8-78.6% -$6.07 / -$6.69 / -$6.38. The "golden zone" is no better than 38.2-50%.
- Candle triggers change $ by under $1 a trade (FX -$4.95 to -$5.81). Engulfing / close-beyond lose least; hammers are
  no better than no candle.
- S/R confluence: no help (FX -$5.50 vs -$5.58; crypto worse). EMA200 / higher-timeframe / London+NY help by
  $0.30-1.50 a trade, never to a profit. All three together (S/R + EMA200 + HTF): FX -$5.69, gold -$0.10 / -$1.56 /
  +$1.75, crypto -$3.26 / -$6.85 / -$4.40.
- Exits: the leg-high target wins 57-61% of trades and still loses -$1.33 to -$5.91 a trade.
- Markets: every one loses on average. Gold is closest to 0 (-$1.49 / -$1.09 / -$0.53).
Status: FAILED (backtest). Live bots untouched. `results/round102/trades.pkl` not for git.
