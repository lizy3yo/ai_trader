# Hunt batch 12 plan (2026-11-26), written before testing

Short transcripts read directly, long ones by a read-only helper. Costs XM Standard; ETFs 5 bp per side (QS 0.03% where
the video uses it); stocks 5 bp per leg per side. Pass bars unchanged (trading: t >= 3, beats coin by 0.02R, > half of
markets, both halves; calendar / ETF rules: trade t >= 3, both halves positive, and the investing line vs buy-and-hold shown).

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | NR7 breakout (jru82ZF1BKo, SoloQuantTrader; NQ daily 2010-26, 119 trades, 66% win) | yesterday's range is the narrowest of the last 7 bars (ties count) and today closes above yesterday's high -> long next open; stop 3 x ATR(14, simple average) from the fill; exit after 21 bars held. One trade at a time. Variant: mirror shorts | US100 D1 (video) + 11 markets D1 |
| 2 | Turn of the month (OX2w8nGU1V4, Models And Money) | buy at the close of the day before the last trading day, sell at the close of trading day 3 of the new month (4 days in). Variant: last-day close -> first-day close | SPY 1993+, QQQ, US500Cash D1 |
| 3 | Pairs trading (qOsjfj5z_58, Algovibes) | walk-forward (the video picks pairs with hindsight): every 6 months, on the past 2 years of today's S&P 500 members, keep pairs with price correlation > 0.98 and an Engle-Granger residual t < -3.9 (~1%); trade the 5 most negative for the next 6 months: 30-day rolling OLS spread, 30-day z; z < -1.5 long spread / > +1.5 short; exit at abs z < 0.5, stop abs z > 3, max 30 days; fill next close; $1,000 vs beta x $1,000; 5 bp per leg per side | data/sp500 2006-2026 (survivorship bias) |
| 4 | TTM Squeeze (Gr1UfCgn9DA, Trade Pro) | momentum = linear-regression value (20) of close - avg(avg(20-high, 20-low), SMA20); crosses above 0 above EMA200 -> long next open (mirror); stop 2 ATR, 2R | 11 markets H1 and H4 (video: forex, timeframe not stated) |
| 5 | Gap fade (S08cufT-FgQ, KNOWN ISSUE; own test PF 0.91) | US500 gap at 09:30 vs prior 16:00 close of 0.05%-0.3% and not filled in the first 5-min bar -> fade at the 09:35 open; target prior close, stop same distance; out by 10:30 | US500 + US100 M5 (2025-06+) |
| 6 | Turnaround Tuesday (HClGJJgzv4U, Quantified Strategies) | Monday close < Friday close -> buy at Monday's close; sell at the close when close > yesterday's high or after 5 days | SPY 1993+, QQQ, US500Cash D1 |
| 7 | TLT end-of-month (pgZaqAC7_ks, Quantified Strategies) | (a) long TLT from the close of the 4th-last trading day to the close of the last; (b) short from the last day's close to the close of trading day 7 of the new month; (c) both; 0.03% per side | TLT 2002+ vs buy-and-hold TLT |
| - | XLl4BaM3t1o | duplicate: inside bar + NR4 (inside-bar family, batch 10; no numbers shown) | - |
| - | ezFVU_rZgKk | duplicate: discretionary break-and-retest above the 200-day MA (7 replay trades) | - |
| - | BD0KOQSnMvg | not testable: proprietary VIX system sold by webinar, rules hidden (13 round trips shown) | - |
| - | hUVjT0I--CM | not testable: 4 trades in 14 years (Bitcoin halving +-500 days); the video itself says 4 trades prove nothing | - |

## Robustness checks for the TLT end-of-month rule (written after the first run, before running them)
Rule 7 passed (long t 3.8; long + short 6.9%/yr, worst drop -22% vs TLT hold 3.5%, -48%). Checks:
1. Neighbour days: long from the 3rd-last / 5th-last day; short covered on day 5 / day 9.  2. Costs x3 (0.09% per side).
3. Same rule on IEF (7-10 year Treasuries) and on SHY (1-3 year, should be weaker if it is a duration/flow effect).
4. Year by year (share of positive years), and 2016+ only.  5. Random 4-day long windows on TLT (1,000 draws, same count):
   the rule's average must beat 95% of draws.
Rule 6 (Turnaround Tuesday) is strong on SPY/QQQ (t 5.2 / 3.1) but is the S&P dip-buying family already proven (WHAT_WORKS 2A):
recorded as a duplicate that confirms that family.

Result: long leg robust (neighbour days t 3.3-3.7, IEF long t 4.2, beats 99.9% of random windows, 2016+ t 2.6 for the combo); short leg fragile (day 5 / day 9 t 1.5 / 1.9); costs x3 cut the combo to t 2.3. Verdict: PASS for the LONG end-of-month leg only; the short leg is not reliable.
