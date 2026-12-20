# Hunt batch 23 plan (2026-11-27), written before testing - new rules from screen files s029-s034

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Prior-day range breakout on gold (CdkCkHJ_Qfo, Eddy Pips Trading testing Rampton FX; 100 manual trades, 41% win, +22% at 0.5% risk) | trading day = 18:00-17:00 NY. Yesterday's high H and low L, range r. If today opens inside the range: buy stop at H with the stop at L + 0.9r and target H + 0.25r (2.5R); sell stop at L with the stop at L + 0.1r and target L - 0.25r. The first one filled cancels the other; both cancelled if nothing fills by 12:00 NY; open trades close at 17:00 NY | GOLD M15 2022-26 and H1 2010-26; 11 markets H1 |
| 2 | Bill Williams Market Facilitation Index (ngV0dGe3eqM, Quantified Strategies; 358 trades, 4.7%/yr, invested 25%) | SPY daily: MFI = (high - low) / volume. Buy at the close when MFI is above yesterday's, volume is below yesterday's, and MFI is below its 21-day average. Exit not stated in the transcript -> Quantified Strategies' usual exit: sell at the close when the close is above yesterday's high (variant: after 5 days). 0.05% per side | SPY 1993-2026, QQQ |

## Control for #2 (added after the first run, before running it)
SPY with the QS exit gave t 3.9. Because "sell when the close is above yesterday's high" makes many S&P entries look good, the
MFI entry must beat random entry days with the same exit (same number of trades, 300 draws) by a clear margin (rule average above
the 95th percentile of the random averages) to count.
