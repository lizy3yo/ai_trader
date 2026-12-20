# Hunt batch 13 plan (2026-11-26), written before testing

Rules extracted by two read-only helpers. Costs XM Standard; ETFs 5 bp per side; pass bars unchanged
(investing: better Sharpe AND smaller worst drop than buy-and-hold AND CAGR within 1%/yr; calendar trades: t >= 3 and both halves).

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | TQQQ timing, 4 rules (aVRDVXtBUmg, The Antifragile Investor) | synthetic 3x QQQ = 3 x QQQ daily return - 0.95%/yr fee - 2 x cash rate (BIL from 2007, 3%/yr before); signal at close t, held on day t+1; cash earns BIL. Main = rule 4 (new): 20-day realised vol of QQQ (sample sd x sqrt 252) < 30% -> 3x QQQ, else cash. Checks: 25% / 35% threshold, 10 / 60-day lookback, same rule on SPY (3x SPY), 0.2% per switch. Also rule 2 (S&P 200-day with a 4% buffer -> 3x QQQ) and rule 3 (QQQ, switch to 3x after a 25% drop, back at a new high) | QQQ 1999+, SPY, BIL |
| 2 | Santa Claus rally (Jano-r0IwI8, TradeWaveAI) | buy at the open of the first trading day on/after Dec 20, sell at the close of the last trading day on/before Jan 7. Info: midterm-year Sep 27 -> Jul 18 hold (too few cases to judge) | SPY 1993+, US500Cash D1 |
| 3 | OPEX week (VpiNOEPbgss, Quantified Strategies) | (a) buy at the Monday open of the week with the 3rd Friday, sell at the Friday close; (b) sell at the Friday open instead; (c) short the 3rd Friday open -> close. Quad-witching months shown separately | SPY 1993+, QQQ |
| 4 | BTC/ETH ratio switch (YB45lDG3FTc, Algovibes) | ratio = BTC/ETH daily close; 30-day mean and sd; ratio < mean - 1 sd -> hold BTC; ratio > mean + 2 sd -> hold ETH; always in one coin; switch at the next day's close (also same close, as the video); 0.2% per switch. Compare with holding ETH and holding BTC | XM BTCUSD + ETHUSD D1 |
| 5 | 4 lower highs reversal (RX-yyFHVwdk, Trading Steady) | after 4 lower daily highs in a row, place a buy stop at the previous day's high each day until filled; exit at that day's close (mirror: 4 higher lows, sell stop at the previous low). Results in units of ATR(14) | US500, US100, US30, UK100, GER40, JP225, EU50, FRA40, AUS200 D1 + 11 markets D1 |
| - | QGuOSx6CItg | not testable: the "Slingshot Squeeze" entry is a paid indicator (exit idea only) | - |
| - | Z6TJR2U3EiI | duplicate: gap fade / gap-and-go (gap-fade and First Candle families); the video's own 3,465 trades find no edge | - |
| - | obxfqsc03iQ | duplicate: squeeze momentum (TTM family, batch 12); the video's own test: 4 of 21 runs survive costs | - |
| - | gOQ-8waQeJE | duplicate: gold/silver ratio Bollinger + RSI (mean-reversion family), no settings given, one year | - |
| - | oaBtdQRt0eA | not testable: live diary of CFD financing carry, discretionary, needs historical financing rates | - |

Added after the run (not part of the bar): Santa SPY +1.18% vs random 12-day SPY windows +0.40% -> beats only 90.6% of draws (drift explains most of it). TQQQ vol rule: its -77% worst drop is Oct 2007 -> May 2009.
