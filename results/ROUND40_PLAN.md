# Round 40 plan (written 2026-12-01, before any result): bounce after a panic hour (forced selling / buying)

A sudden, very heavy-volume hour usually means forced orders (stop-outs, margin calls, liquidations), which tend to push
price too far. Idea: after such a crash hour, buy for a partial bounce; after such a spike hour, sell for a partial
pull-back. Earlier "big candle" and "extreme fade" tests did not require the panic volume. Own design, no questions.
Markets: GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, NY time).

## Rule (decided at hour closes)
Panic hour: the hour's close-to-close move is at least k x daily ATR (k = 0.75 or 1.0) AND its tick volume is at least
3 x the average of the same hour over the last 20 days.
- **BOUNCE**: after a panic DOWN hour, buy at the next minute's open (ask). Target = half of the hour's drop back up;
  stop = 0.25 ATR below the hour's low (one spread lower); exit after 24 hours.
- **FADE**: after a panic UP hour, sell (bid). Target = half of the rise back down; stop 0.25 ATR above the hour's high
  (two spreads higher); 24 hours.
1R = the distance to the stop; $ = R x $33. One trade at a time per market. Swaps and today's spreads; stop wins ties.
Candidates: 2 sides x 2 sizes x 3 groups (FX, GOLD, CRYPTO) = 12.

## Pass (each candidate) - as rounds 30-35
1. 2017-22 (BUILD): >= 50 trades, average >= +0.10R, monthly t >= 2.0, more than half of the group's markets positive,
   beats >= 95% of 200 random-timing draws (same market, same side, same target and stop distance in ATR, same 24 hours,
   random day within +-60 days at the same clock time).
2. 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the 2017-22 and 2023-24 averages stay > 0.
3. 2025-26: average > 0 and $/month > 0.
Lot-size check for any pass. Tool: `tools/round40.py` -> `results/round40/results.txt`.

## Result (2026-12-01, `results/round40/results.txt`): 0 of 12 pass
Panic hours (>= 0.75 ATR in one hour on >= 3x normal volume) are rare: FX 26-60 trades in 6 years (all seven pooled),
gold 0-11, crypto 8-27. Crypto bounces were good in 2017-22 (k 0.75: +0.29R, 63% wins, beats random 99%; k 1.0: +0.73R,
14 trades) but -0.30 / -0.18R in 2025-26; FX bounces / fades lose in 2023-24 (-0.6 to -1.0R); gold loses. Status: FAILED.
No bot written, live bots NOT changed.
