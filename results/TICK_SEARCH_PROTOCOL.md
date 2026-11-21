# Tick-level scalping search — pre-registered protocol (2026-11-13)

Written BEFORE any result was seen. The user challenged me to build a fast
"robot" like the video EA but profitable. Expected odds: low (< 1 in 20).

## Data
- Real XM ticks (bid + ask) from MT5, 2026-06-30 -> 2026-11-12 (MT5 has no
  older ticks), `tools/export_ticks.py` -> `data/ticks/*.npz`.
- Markets (most liquid, cheapest spreads on this account): GOLD, US500Cash,
  US100Cash, EURUSD, GBPUSD, USDJPY, BTCUSD.
- Aggregated to 10-second bid/ask bars with tick counts and up/down ticks.

## Costs (real, no estimating)
- Long: buy at ASK, sell at BID. Short: sell at BID, buy back at ASK.
- Stops and targets are checked on the bid (long) / ask (short) highs and lows.
  If a stop and a target are both inside one 10-second bar, the STOP counts.
- Entry at the NEXT bar's open (no same-bar look-ahead).
- Swap ignored (all trades close within 60 minutes, intraday).

## Ideas (only things candle data cannot see) — 33 settings per market
1. BURST_FOLLOW: ticks in the last 60 s >= k x the 30-min median (k 3, 5) AND
   the mid moved >= m x the current spread in those 60 s (m 3, 6) -> trade in
   that direction. Hold H = 5 / 15 / 60 min. Stop = 1.5 x the burst move.
2. BURST_FADE: the same trigger, opposite direction (same grid).
3. IMBALANCE: over the last 2 min, (up ticks - down ticks) / all ticks >= th
   (0.3, 0.5) with tick count >= 2 x normal -> follow. Hold 5 / 15 / 60 min.
   Stop = 3 x the 60-min average 1-min range.
4. SPREAD_SPIKE_FADE: the spread jumps > 3 x its 30-min median while the mid
   moves > 5 x the normal spread in 30 s; when the spread is back under
   1.5 x median, fade the move. Hold 5 / 15 min. Stop = 1 x the move.
5. TIGHT_SPREAD_BREAKOUT: break of the 30-min high/low taken ONLY while the
   spread is in its tightest 20% of the last day; hold 60 min; stop = the
   other side of the 30-min range.
One position per market at a time; after an exit, no new entry for 60 s.

## Splits and pass rules
- Days in time order: first 60% TRAIN, next 20% VALIDATION, last 20% LOCKED TEST.
- A setting is a FINALIST only if ALL hold:
  1. train avg net R > 0 and validation avg net R > 0
  2. train+validation t-stat >= 3.0 (about 231 settings are tried)
  3. beats a coin-flip direction at the same entry times (20 seeds), p < 0.05
  4. still positive on train+validation with the spread +25%
  5. at least 100 trades on train+validation
- Each finalist gets ONE look at the locked test: PASS = avg net R > 0 and
  t >= 1.65. No re-tuning after the test is seen.
- A pass is still only a candidate for a demo forward test, not proof.

## Amendment 1 (2026-11-13, after a pipeline check on ~2 weeks of data, BEFORE the real run)
The pipeline check showed the burst / imbalance / spike triggers almost never
fire on these busy markets (gold: 60-s tick count >= 3x normal is the 99.9th
percentile; k=5 never fired), so most settings could not reach 100 trades.
Thresholds were changed for TRIGGER FREQUENCY ONLY; the profit of these ideas
was not looked at (the check only printed the tight-spread breakout rows):
  BURST k: 3, 5  ->  1.5, 2        (m 3, 6 unchanged)
  IMBALANCE: th 0.3, 0.5 -> 0.2, 0.3 and count >= 1.5x normal (was 2x)
  SPREAD_SPIKE_FADE: spike > 2x median spread (was 3x), move > 3x (was 5x)
Everything else unchanged. Same 33 settings per market.
