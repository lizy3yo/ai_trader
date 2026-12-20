# The Trading Channel: rules taken from 58 of his videos (written 2026-11-28, before any result)

User: "https://www.youtube.com/@thetradingchannel what i meant is this". The channel's 374 videos were listed, 202 strategy
videos picked, and the top 60 by views queued. 58 were transcribed (2 were blocked by YouTube's bot check and are skipped).
Six read-only helpers wrote the rules to `results/yt_hunt/screen/s075.json` - `s080.json`.
Screen: 50 duplicate, 5 not testable, 2 not a strategy, 1 new. Almost every video uses one template ("conditions,
entry, stop, discipline"): a trend or level, a candle trigger, a stop about 1 ATR(14) beyond the pattern, a 1.4R target.
He publishes no track record (one hand-marked USDJPY 2021 sample, 18 wins / 11 losses, no costs).

Two videos were marked duplicate / not testable but are **harmonic patterns** (Gartley `2Q3ozkuF17s`, Cypher
`tNkibT_htPk`), which are not in `TESTED_FAMILIES.md` (only plain Fibonacci levels are) and can be coded on a ZigZag,
so they are tested here as a new family. His two core templates are tested family duplicates, but because the user
asked about this channel they are re-checked once with HIS exact numbers (1 ATR stop, 1.4R target).

## Rules (long; short = mirror). Signals on completed bars; entry at the next bar's open unless stated.
- **R1 Trend pullback + candle (his core template; KO7lX7-Fi7U, PJXaNf9bn_Q, sKOz0hJpiaU, hEUALimWs7E)**: close > EMA50
  and EMA20 > EMA50 (trend), the bar's low touches EMA20 (low <= EMA20) and it closes above EMA50, and the bar is a
  bullish engulfing (body engulfs the prior bar's body, prior bar red) or a hammer (lower wick >= 2 x body, close in the
  top third of the range). Stop: signal-bar low - 1 ATR(14). Target 1.4R.
- **R2 Break and retest (Vn--73OrjBU, vbM2R2CM96Q, NzsXWwqH56M)**: swing high = a high with 5 lower highs each side
  (known 5 bars later). A close above the latest confirmed swing high = break; within the next 20 bars a bar whose low
  comes back to within 0.2 ATR of the level, and which closes green above the level, triggers; close > EMA50 at the
  trigger. Stop: trigger-bar low - 1 ATR. Target 1.4R. One trade per level.
- **R3 ATR-sized false-breakout fade (FsrKOqRlXMo, the one new rule)**: swing low = a low with 2 higher lows each
  side (known 2 bars later). A bar whose low breaks the latest confirmed swing low and whose range is 1-2 x ATR(14)
  -> buy (against the break) at the next open (his "at the candle close"). Stop: that bar's low - 1 ATR. Target 1R.
- **R4 Harmonic Gartley + Cypher (2Q3ozkuF17s, tNkibT_htPk)**: causal ATR ZigZag (k = 2; a pivot exists only from its
  confirmation bar). Last four confirmed pivots X (low), A (high), B (low), C (high), bullish:
  - Gartley: AB / XA retrace 0.55-0.70 (his 0.618, not past 0.786); BC / AB retrace 0.382-0.886, C < A;
    D = A - 0.786 x XA.
  - Cypher: AB / XA retrace 0.382-0.618; C beyond A with (C - X) / (A - X) 1.272-1.414; D = C - 0.786 x (C - X).
  After C is confirmed, a buy LIMIT at D (filled when the bid reaches D - spread, at D or a better open). Cancelled if
  price first trades above C, or after 100 bars. Stop: X - 0.1 ATR. Target: D + 0.382 x (A - D) for Gartley,
  D + 0.382 x (C - D) for Cypher (both his "0.382 retracement of the last leg"). Skip if the stop is not below D.

All rules: one open trade per rule per market, out after 200 bars at most; timeframes **15-min, 1-hour, 4-hour**
(he uses 1h / 4h; 15-min added for the user's "more trades"); long + short.
Choices not stated by him: EMA20 > EMA50 as the trend test, the swing widths (5 / 2), the 0.2 ATR retest band, the
20-bar retest window, the ratio bands around his single numbers, the ZigZag k, the 100- and 200-bar caps.

## Markets and costs
Standard set: EURUSD GBPUSD USDJPY USDCHF USDCAD AUDUSD NZDUSD GOLD BTCUSD US500Cash US100Cash, XM 1-minute data turned
into bars on New York time, 2017-2026. Recorded spread (buy at ask, short exits pay the spread); XM's current swap for
each 17:00 NY rollover held (FX and gold Wednesday x3, indices Friday x3, crypto every night; non-FX scaled to the price
at the time). R = profit / stop distance.

## Pass (per rule x timeframe = 12 configs)
Pooled over the 11 markets: >= 150 trades, per-day t >= 3 over 2017-26, positive in BUILD 2017-22, CHECK 2023-24 and
EXAM 2025-26, positive with double spread, and better than RANDOM entries with each trade's own stop / target geometry
at random times in the same market, period and direction (20 seeds) in every period.
12 configs: about 0.02 would pass all of this by chance. A single market (GOLD reported separately) positive in all three
periods with t >= 2.5 is a watch item only. Also reported: zero costs.

## Result (2026-11-28, `results/ttc_rules.txt`): FAILED, 0 of 12 configs pass
| Rule | 15-min | 1-hour | 4-hour | before costs (best) |
|---|---|---|---|---|
| R1 pullback + candle (his core template) | -0.239R (69,169 trades) | -0.129R (17,590) | -0.074R (4,523) | about 0.00R |
| R2 break and retest | -0.228R (42,058) | -0.125R (10,897) | -0.083R (3,058) | about 0.00R |
| R3 false-break fade (the new rule) | -0.232R (122,276) | -0.129R (31,620) | -0.089R (9,122) | +0.010R |
| R4 harmonic Gartley / Cypher | -0.228R (6,599) | -0.096R (1,733) | +0.006R (426) | +0.113R (15-min, t 6.2) |
His two core templates have NO edge even with zero costs (about 0.00R on 4-hour, slightly negative on 15-min / 1-hour):
they are as good as random entries with the same stop and target, and the spread then makes them lose. No single market
reaches the watch bar. GOLD: every rule negative or flat on every timeframe (best R4 4h +0.047R on 271 trades, t 0.6).
The one real finding: harmonic patterns have a small pre-cost edge (15-min +0.113R t 6.2, 1-hour +0.086R t 2.5, beating
random in every period), but the target (0.382 of the last leg) is so close that XM Standard spreads turn it into
-0.228R / -0.096R. 4-hour harmonics (where costs are small) are flat (+0.006R, check +0.148, exam -0.059).
Verdict: The Trading Channel's strategies, coded with his own numbers, do not make money on XM Standard.
