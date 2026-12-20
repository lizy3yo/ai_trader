# Hunt batch 14 plan (2026-11-26), written before testing

Short transcripts read directly, long ones by a read-only helper. ETFs 5 bp per side; XM costs + swaps for XM markets.
Calendar rules: trade t >= 3 with both halves positive AND the window must beat 95% of random same-length windows.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | 5 seasonal strategies (AX8g8iy1CJE, Quantified Strategies) | (a) Santa: buy the close of the first Friday after Dec 14, sell the close of the 3rd trading day of January; (b) Russell rebalance: buy the close of the first trading day after Jun 23, sell the close of the first trading day of July; (c) Easter: Wednesday close -> Thursday close before Good Friday; (d) Thanksgiving: Tuesday close -> Wednesday close; (e) turn of the month (5 days before -> day 3) = family already failed, shown for reference | SPY 1993+, IWM 2000+ (b), QQQ |
| 2 | Short the S&P with SPXU (w_KO5txpSD8, Kyle Spangler) | synthetic SPXU = -3 x SPY daily (0.9%/yr fee, open/high/low from SPY's), Heikin Ashi on it: buy at the close on the 2nd bullish HA candle in a row closing above SMA9; sell on the first bearish HA candle, the 7th bullish candle, a close below SMA8, +22% target or a 3% trailing stop (close-based) | SPY 2010+ |
| 3 | BTC 2/116 SMA (9AAghPcWFQ4, Bitcoin Strategy; fitted by grid search) | SMA2 > SMA116 -> long next open, below -> short (also long-only / flat); 1x; XM costs + swaps. Overfit check: 2/100, 2/150, 5/116, 10/116, and the 44/109 cross from 8ODovXCS8E4 | XM BTCUSD D1 |
| 4 | Gold triple-swap capture (UUuXG53SjlI, Prosperity Algo) | Wednesday: short gold at the last bar before the daily close (16:55 NY), cover at the first bar after the reopen (18:00 NY), paying the real bar spreads; collect 3 x today's XM short swap (+$16.81/lot/night). Per-lot P&L, t on per-trade results | XM GOLD M5 (2025-06+), M1 (2026-07+) |
| 5 | TLT month-end, 7-day version (N7PnyY132fk, Quantified Strategies, older video) - variant of the batch-12 pass | long TLT from the 7th-last trading day's close to the month's last close; short to the 7th trading day | TLT 2002+ |
| - | HjpJEIV3-mA | duplicate: liquidity sweep of 2+ wicks at a swing + pin-bar stop entry (SMC / false-breakout fade families); ~11 hand-picked trades | - |
| - | PFrhmzC7Wtw | duplicate: buy-and-hold ranking of 11 leveraged ETFs chosen in hindsight (no rule) | - |
| - | 8ODovXCS8E4 | duplicate: Bitcoin 44/109 SMA cross (moving-average cross family; run as a check in #3) | - |
| - | 2zx8Y0fMOFU | not testable: essay on overfitting, rules not disclosed | - |
| - | 2ofwLpNlKsc | not testable: no speech in the audio | - |
