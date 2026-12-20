# Hunt batch 18 plan (2026-11-26), written before testing - new rules from the round-4 transcript screen

Source: transcript screen of the round-4 pool (results/yt_hunt/screen/s001-s009.json, 111 videos so far: 5 new families).
Screening transcripts are Whisper base.en/small.en; the tested videos' rules were checked against the transcript text.
Costs XM Standard; pass bar unchanged. Investing rules: better Sharpe AND smaller worst drop AND CAGR within 1%/yr.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Failed opening-range fade + Williams VIX Fix (VNQbHIa5KE8, Chad Trades; "90% win rate", hand-picked days) | range = 9:30-9:45 NY high/low. Trend = EMA20 > 50 > 100 > 200 (long) or the reverse (short) on the chart's own bars. Long: after 9:45 price trades at or below range low + 10% of the range (against the trend), Williams VIX Fix (22, BB 20/2, 0.85 x 50-bar max) is green on a bar and not green on the next ("pink" bar) -> buy when a later close beats that bar's high (within 6 bars); stop at the day's low so far; target the range high. Mirror for shorts with the inverted VIX Fix. Entries until 12:00, out at 15:55 | US100, US500 M5 (2025-06+) and M15 (2022-08+) |
| 2 | Gann Square of 9 (16kGbl7p2JY / re-upload QR-V3hmMPfU, Equity Global; their own test -0.01R over 9,360 trades) | price scaled to whole units (FX x10,000, JPY pairs x100, others x1). From the latest confirmed swing high (2 bars each side): supports (sqrt(H) - k/4)^2, k = 1..4; from the latest swing low: resistances (sqrt(L) + k/4)^2. Long when a bar trades through a support and closes back above it; stop 0.5 ATR below the bar's low; target 2R; out after 30 bars. Mirror at resistances. Variant: only with the EMA200 | 11 markets H1, H4, D1 |
| 3 | Gold trend with a Treasury filter (3FOB45B8IAk, Quantified Strategies) | month end: hold GLD next month if GLD's AND IEF's 12-month total returns are both > 0, else T-bills (BIL). Compare: GLD buy-and-hold and gold-only 12-month filter (to see what the bond filter adds) | GLD, IEF, BIL 2005-2026 |
| 4 | Risk parity with volatility targeting (AQV4B8jR9Rw, Perspicium Analytics) | month end: weights of SPY, TLT, GLD inverse to their 60-day volatility; scale the whole portfolio to 10% annual volatility (60-day covariance), leverage capped at 2x, borrowed money costs the T-bill rate (BIL). Compare SPY and 60/40 | SPY, TLT, GLD, BIL 2007-2026 |
| 5 | Crypto weekly 4-week momentum (C_h6WzGDyuA, screened as dual-momentum duplicate; tested because the rule is cheap and on our coins) | each week: hold the coin if its trailing 4-week return > 0, else cash; 0.1% cost per switch; no swap on either side (spot comparison). Compare holding | BTC 2013-2026, ETH 2016-2026 (daily closes) |

## Robustness addendum (written after the first run, before any robustness run)
First run: #3 gold + bond filter passes 2005-26 but not from 2016, and the gold-only filter fails; #4 risk parity with vol
targeting passes vs SPY and 60/40; #5 crypto 4-week momentum passes on BTC (narrowly) and ETH. Each must survive ALL of:
- #3: lookback 6 / 9 / 12 months; TLT instead of IEF; weekly instead of monthly; both halves (2005-15, 2016-26).
- #4: vol target 8 / 12%; vol window 20 / 120 days; leverage cap 1.5x; borrowing at T-bills + 1.5%/yr; both halves
  (2007-16, 2017-26); no gold (SPY/TLT only). Plus how it compares with the batch-3 max-Sharpe pass.
- #5: lookback 2 / 3 / 6 / 8 weeks; XM swap on the long CFD every night in the market (BTC/ETH yaml swap points);
  both halves; daily check instead of weekly. Also its month-by-month correlation with the batch-11 Keltner pass
  (if > 0.6 it is the same crypto-trend edge, not a new one).
