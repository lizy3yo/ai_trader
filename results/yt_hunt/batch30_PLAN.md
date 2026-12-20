# Hunt batch 30 plan (2026-11-27), written before testing - new rules from search round 6 (screen files s061-s062)

Search round 6: 99 new terms (`queries6.txt`), registry 28,923 -> 38,298. Title screen: 185 promising (99 named a tested family);
23 set aside by eye, 7 already screened in round 4, 56 transcribed and screened: 2 new rules. Rules from medium.en transcripts.

## Part A - Presidential Election Cycle (2JrqplU9wLc BacktestedHub; video: SPY 10 years, 9 trades, 0.8%/yr vs 15% hold)
Hold the S&P 500 from the first trading day of October in the midterm year (year mod 4 = 2) to the last trading day of the
pre-election year (year mod 4 = 3); otherwise cash earning the 3-month T-bill (^IRX). Data: ^GSPC daily 1928-2026 (price index,
no dividends, both sides compared the same way) and SPY total return 1993-2026; 0.05% per switch.
Pass (investing rule): monthly S&P returns inside the window beat months outside it with Welch t >= 3, the gap is positive in
both halves of history (1928-76, 1977-2026), and the strategy's Sharpe is at least the buy-and-hold Sharpe. Also CAGR / worst
drop vs holding, and the window's place among all 48 possible 15-month start months of the 4-year cycle (rank, not a pass bar).

## Part B - Gotobi days, USDJPY (TxNrfJ_E_mY Models And Money; academic: Ito & Yamada 2017, Bessho et al 2023)
Gotobi day = 5th, 10th, 15th, 20th, 25th, 30th; if it falls on a weekend, the previous business day (Japanese holidays not
modelled - no holiday calendar installed). Trade: buy USDJPY at the open of the 03:00 Tokyo H1 bar, sell at the open of the
10:00 Tokyo bar (~the 9:55 fix), XM spread at both ends. Data: USDJPY H1 2010-2026 (MT5, converted to Tokyo time).
Pass: Gotobi mornings average > 0 after costs with t >= 3, beat ordinary mornings (same window, Welch t >= 2), positive in both
halves (2010-18, 2018-26). Also the post-fix fade (sell 10:00, buy back 12:00 Tokyo) as the video's test 3, report only.
