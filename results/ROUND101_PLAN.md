# Round 101 plan (written 2026-12-08, before any result of this round): plain market structure (HH / HL, LH / LL) + confluences

The user: "have you test higher high lower low also ... the basic simple one ... check if this works with different
confluence". Market structure only appeared before inside YouTube / SMC systems (all failed, older cost engine); the
plain rule with a confluence grid on the standard universe at today's costs is new.

## Structure (swing points = 3-bar fractals, known 3 bars after the swing)
- UP: last swing high > the one before (higher high) AND last swing low > the one before (higher low), and no close
  below the last swing low since. DOWN: the mirror (lower high + lower low, no close above the last swing high).
- Entry S1 break of structure (BOS): in UP, the first close above the last swing high -> buy next open.
- Entry S2 higher low: the moment a new swing low is confirmed that is higher than the previous one while the highs are
  rising (HH + HL), and the close is above it -> buy next open. Sells are the mirror.
- Stop 0.1 ATR(14) beyond the last swing low (S1) / the new higher low (S2). Stops under 3 spreads are skipped.
- Exits: 1R, 2R, 3R target (out after 100 bars) or RIDE = hold until the structure breaks (close beyond the last swing
  low / high), next open. One trade at a time per market and version.

## Confluences (each one alone, plus none and all-three)
C0 none; C1 EMA200 side (buy above / sell below); C2 higher-timeframe structure agrees (15m -> 1h, 1h -> 4h, 4h ->
daily; last fully closed higher-timeframe bar); C3 RSI(14) > 50 for buys / < 50 for sells; C4 ADX(14) >= 25;
C5 London + New York hours (03:00-12:00 New York); C6 = C1 + C2 + C3 together.
Tries: 2 entries x 7 confluences x 4 exits x 3 bar sizes (15m / 1h / 4h) = 168 per group (FX / GOLD / CRYPTO), 504 in all.

## Data, costs, gate (same as rounds 99-100)
XM minute data, New York clock; today's XM spread + 1.5 x spread check; swaps; minute-path stops. $ = R x $33 a trade
(x 0.30 for the $500 x 2% account). BUILD 2017-22: n >= 100, average > 0, t >= 2; CHECK 2023-24 > 0; EXAM 2025-26 > 0;
> 0 at 1.5 x spread in all three; beats random entries >= 90% (BUILD and CHECK + EXAM); a crypto pass must also add money
on top of the Keltner bots. Also reported: does each confluence improve the plain rule (pooled average R vs C0)?
Tool: `tools/round101.py` -> `results/round101/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-08, `results/round101/results.txt`, `overlap.txt`): FAILED (crypto 4h BOS + EMA200 = watch)
- Coding check: the GOLD 1h signals of 26 Nov 2026 match the candles (HH 3606 + HL 3561 -> buy, structure off when the
  low broke an hour later).
- **FX: 0 of 168** positive in all three periods; every pair loses -$4 to -$9 a trade. **GOLD: 0 pass the gate**
  (41 of 168 positive in all periods but BUILD t <= 1.7; gold pooled -$1.23 / -$2.57 / +$1.69 a trade).
- **Confluences** (pooled, $ a trade): none turns a loss into a profit. FX: London+NY hours helps most (-$5.63 -> -$4.24
  in 2017-22), still losing. Gold: EMA200 + HTF + RSI is best (+$0.18 / -$2.81 / +$4.55). Crypto: EMA200 and
  EMA200 + HTF + RSI help most (-$2.08 -> -$0.42 / -$0.60 in 2017-22), still losing.
- **CRYPTO: 13 of 168 pass the gate, 4 also beat random entries**: 1h BOS + London/NY 2R; 4h BOS + EMA200 ride;
  4h higher low + EMA200 3R; 4h higher low + EMA200 ride.
- **None adds money on top of the Keltner bots in all three periods.** Closest: 4h BOS + EMA200 ride. At Keltner's own
  worst drop it makes $12.4 / $30.0 / $9.0 a week vs Keltner's $14.0 / $17.8 / $4.4, so it fails 2017-22 only.
  Alone: $6.9 / $10.7 / $7.1 a week, worst drop -$224 to -$309. Its trades outside Keltner's make +$4.03 / +$0.39 /
  -$0.63 each -> watch, not a bot.
Status: FAILED (backtest), crypto 4h BOS + EMA200 = watch. Live bots untouched. `results/round101/trades.pkl` not for git.
