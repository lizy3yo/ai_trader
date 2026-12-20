# Hunt batch 25 plan (2026-11-27), written before testing - new rule from screen files s037-s039

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Breadth-scaled inverse-volatility allocation, Keller style (y9VVoOaJy0s, BestFolio; "1990-2026 9.5%/yr vs S&P 10.6%, worst drop -11.5% vs -55%, Sharpe 0.95") | month end. Offensive assets SPY, IWM, EFA, EEM, VNQ, DBC. Momentum = monthly close above its 12-month average. Positive assets weighted by 1 / 60-day volatility (normalised); the offensive share = the fraction of the 6 that are positive (breadth); the rest goes to IEF. 0.05% per unit traded. Investing bar vs SPY (better Sharpe, smaller worst drop, CAGR within 1%/yr) and vs 60/40 | ETFs 2007-2026 (DBC/EEM history limits the start) |

Robustness, decided now (must survive most): 10-month average; 20- and 120-day volatility; TLT instead of IEF; both halves
(2007-16, 2017-26); and a comparison with the batch-18 risk-parity pass (same family? month-by-month correlation).
