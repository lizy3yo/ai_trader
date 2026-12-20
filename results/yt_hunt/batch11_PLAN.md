# Hunt batch 11 plan (2026-11-26), written before testing

Short transcripts read directly, long ones by a read-only helper. Costs XM Standard; ETFs 5 bp per side; pass bar unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Volume RSI (SXXv3uuc_XQ, Quantified Strategies; 353 trades, +0.5%/trade on SPY 1993+) | Volume RSI(5): up-volume (close > prior close) vs down-volume, Wilder-smoothed, RSI formula. Volume RSI < 20 at the close -> buy at the close; sell at the close when close > yesterday's high (QS style) | SPY 1993+, QQQ; 11 XM markets D1 (tick volume, next-open fills, results in ATR units) |
| 2 | Double CCI (q3I0PN12axM, backtest graveyard) | CCI(25) and CCI(50) both > 0 and close > EMA34 (first bar all three are true) -> long next open; stop 2 ATR(14), target 3 ATR (mirror short) | 11 markets H1 and H4 (video: DOGE, timeframe not stated) |
| 3 | Follow Line + HMA + Choppiness (7u41sM2vyjo, Tradingade) | Follow Line (Kivanc defaults: BB 21 / 1 sd, ATR 5): close above the upper band -> line = low - ATR, below the lower band -> high + ATR, the line never moves against its trend; trend flips up + close > HMA(60) + Choppiness(14) < 40 -> long next open (mirror). Stop 2%, half off at +4%, rest at +8% (crypto); other markets: the same multiple of median M15 ATR as 2% is on BTC | BTC + ETH M15 (video: one altcoin, 15m) + 11 markets M15 |
| 4 | Overnight bounce after a 20% intraday crash (mUPzr5MSWjg, StrategyQuant) | stock closes > 20% below its open and above $3 -> buy at the close, sell next open; max 5 a day, biggest drops first. Video: Russell 2000 small caps (not available) -> today's S&P 500 members, for information only | data/sp500 1995+ |
| 5 | Keltner breakout, middle-line exit (DhnwMO6bjQg, AlgoTrading Strategies) - variant of the Keltner family | EMA(24) +- 2 x ATR(24); close above the upper band while flat -> long next open; exit next open after a close below the EMA. Long only, no stop (results per 2 ATR) | BTC + ETH H4 (video) + 11 markets H4 |
| - | JDcBmM-FLV0 | duplicate: band re-entry fade, always in (Bollinger mean-reversion family with ATR bands); Kevin Davey's own 44-market walk-forward rejects it (33% of cases profitable) | - |
| - | P7kjwBRXRrM | duplicate: close under a 1-ATR Keltner band above the 200 MA, exit at the middle (Bollinger mean reversion with trend filter) | - |
| - | -yyNmg1-98U | duplicate: Parabolic SAR flip + EMA200 + volume (Parabolic SAR family; author does not recommend it) | - |
| - | NyvMgz7RgFE | not testable: a SCHD vs QQQ chart, no rule | - |
| - | ezFVU_rZgKk | download blocked (HTTP 403); retried with batch 12 | - |

## Robustness checks (written after the first run, before running them)
Rule 5 (Keltner EMA24 +- 2 ATR breakout, middle-line exit) passed on BTC + ETH H4 (+1.10R per 2 ATR, t 4.9) but not on the
other 9 markets. Checks, all on BTC + ETH H4:
1. Random long entries (same count per market, same middle-line exit), 200 draws: the rule must beat 95% of draws.
2. Neighbours: length 12 / 36, multiplier 1 / 3.  3. Spread x2.  4. 8-hour bars.  5. Fill one bar late.
6. Trades grouped by month (t on monthly sums); share of profit from the top 10 trades.
7. Overlap with the batch-4 pass (Bollinger 40/2.5 breakout + Force Index exit, same coins): share of Keltner entries
   that happen while a BB+FI trade is open. Mostly overlapping = the same crypto-trend edge, not a new one.
Also rule 1 (Volume RSI) on SPY/QQQ is strong (t 4.5 / 5.6) but it is the same family as the already-proven S&P RSI(2)
dip-buyer (WHAT_WORKS 2A): recorded as a duplicate that confirms that family, not a new strategy.
