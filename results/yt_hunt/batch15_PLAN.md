# Hunt batch 15 plan (2026-11-26), written before testing

Short transcripts read directly, long ones by a read-only helper. Costs XM Standard; ETFs/stocks 5-10 bp per side; pass bars unchanged.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | 3-bar momentum (zLpzTberr2w, TradeSmart) | three green candles in a row, each with a bigger high-low range than the one before -> long next open; exit next open after the squeeze-momentum value (LazyBear, KC length 10) crosses below 0; 10 ATR backup stop. Filter version: signal close above SMMA(100) and RSI(14) < 65 | BTC 2h (from H1) / 4h / D1 (video), CADJPY not in data -> 11 markets H4 and D1 |
| 2 | StochRSI + triple EMA + ATR (ZfCK82BV2ZY, The Trading Muse) | close > EMA8 > EMA14 > EMA50, StochRSI(14,14,3,3) %K crosses above %D with both > 50 -> long next open (mirror); stop 3 ATR, target 2 ATR (original rule) | BTC H1 (video) + 11 markets H1 |
| 3 | DCA vs buy the dip vs yearly lump sum (ITPzA3OUtRM, Bald Investor) | $6,000 a year 1996-2025 on SPY (total return): monthly $500; all cash in on the first close 10% below the all-time high (cash at 0%, and at T-bill rates); $6,000 each January. Variants 5 / 15 / 20% dips | SPY 1996-2025 |
| 4 | 12-1 month momentum, top 30 (B82zrq-L30g, Ceta Research; their own test trails SPY) | every January and July buy the 30 stocks with the best return from 12 months to 1 month ago, equal weight; 10 bp per side | today's S&P 500 members 1995-2026 vs equal-weight hold of the same (survivorship) |
| - | t_YcVKvs4jo | duplicate: DCA vs lump sum on Bitcoin (no trading rule; "dynamic DCA" not specified) | - |
| - | fMMAHumlw7U | duplicate: 30 popular strategies re-tested by the channel; the only full rule (S&P down 3 days -> buy, sell on the first up close) is the S&P dip-buying family | - |
| - | E0ttXxFqGkQ | duplicate: EMA 5/9 cross with EMA/RSI filters on BTC 5-min, settings optimised in-sample | - |
| - | sD2P25HZ93o | not testable: the mean-reversion rule is in an earlier video (only the report is shown here) | - |
| - | ZGzyS98NR4A | not testable: cross-exchange funding data not available; the video's own 3-year test loses after fees | - |
| - | JptPekWx-1M | not testable: XGBoost on CBOE options volumes / macro data (not available); author's own result trails buy-and-hold | - |
