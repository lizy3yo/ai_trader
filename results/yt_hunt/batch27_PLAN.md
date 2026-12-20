# Hunt batch 27 plan (2026-11-27), written before testing - new rules from screen files s052-s055 (end of the pool)

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | VIX signals for the S&P 500 (SoqRHI5ldXs, Quantified Strategies; +0.45-0.55% per trade, 4.6-4.8%/yr, invested 12-13%) | A: buy SPY at the close when VIX closes above its 10-day upper Bollinger band (2 SD). B: buy when VIX makes a new 20-day closing high and RSI(5) of VIX > 65. Exit at the close when SPY closes above yesterday's high. 0.05% per side. Control (decided now): the entry must beat random entry days with the same exit (300 draws, same trade count) above the 95th percentile, as in batch 23 | SPY + ^VIX daily (yfinance, download approved for the hunt) 1993-2026 |
| 2 | Regression slope + center of gravity trend (xxXqTzVu7bw, Dutch Algotrading; "1,000+ trades, +4% per trade") | daily. lr = linear-regression end value over 21 bars; slope = (lr - lr 10 bars ago) / 10; signal = 10-bar average of the slope; COG = Ehlers centre of gravity (10). Long when close > EMA50, slope > 0 and COG rising; exit when the slope crosses below its signal (mirror for shorts). Always-in style, no stop (results in units of 2 ATR at entry) | BTC + ETH D1 (video) + 11 markets D1; month-by-month correlation with the Keltner pass if it passes |
| 3 | The Strat (RNP18fVDZ54, The Trading Guide; concept lecture, no results) | H1 bars. Continuity up = price above the open of the current hour, day, week and month (down = below all four). After an inside bar (high < previous high, low > previous low): buy stop at its high when continuity is up (sell stop at its low when down), valid for the next bar; stop at the other side of the inside bar; target = highest high (lowest low) of the last 20 bars, skipped if that is less than 1R away | US500, US100 H1 (video uses SPY) + 11 markets H1 |

## Overlap checks (added after the first run, before running them)
#1 passed and #2 passed on BTC+ETH. #1 counts as new only if most of its entries are NOT also RSI(2) < 15 dip days (the proven
S&P dip-buyer, WHAT_WORKS 2A); #2 counts as new only if its month-by-month correlation with the Keltner crypto pass is <= 0.6.

## Robustness for #2 (added after the overlap check, before running it)
Overlap: VIX-A days 78% within a day of an RSI(2) dip signal -> #1 is the proven dip-buyer family (duplicate that works).
#2 correlation with Keltner +0.54 -> treated as a separate candidate. It must survive most of: regression length 14 / 30; slope
look-back 5 / 15; EMA 30 / 100; spread x2; each coin alone; longs only; 2021-2026 only; a 2 ATR stop instead of none.
