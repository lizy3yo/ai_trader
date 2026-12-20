# Hunt batch 21 plan (2026-11-27), written before testing - new rules from screen files s020-s023

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | 14-bar extreme fade (Sr9gkLKhORc, ForexDominant; EURUSD 15m, 750 trades, 55% win, PF 1.59) | a bar OPENS below the lowest low of the previous 14 bars while the previous bar opened above it -> buy at that open (mirror: sell above the 14-bar high); stop 79 pips, target 56 pips (0.73% / 0.52% of price on other markets); stop to entry once price has moved 3 x ATR(60) in favour; close at 16:32 NY (23:32 broker), Fridays 13:40 NY | EURUSD M15 2022-26 and H1 2010-26; 11 markets M15 |
| 2 | Minervini trend template + volatility contraction (WJS0YjrdJac, The Backtested Trader; their fair audit +0.48R on 29 trades) | today's 503 S&P 500 stocks, daily. Template: close > SMA50 > SMA150 > SMA200, SMA200 higher than 20 days ago, close >= 1.3 x 52-week low and >= 0.75 x 52-week high, 12-month return in the top 30% of the stocks that day. Contraction: the last 15 days' range is under half of the last 60 days' range. Breakout: close above the 15-day high -> buy next open; stop at the 15-day low, capped at 8% below entry; exit at 3R or on a close below SMA50. No volume rule (no volume data). Compared with random entries on the same days with the same stop and exits | S&P 500 stocks 1996-2026 (survivor-only) |
| 3 | Oil weekday rule (uZnmmJVqe9Q; screened as day-of-week duplicate, tested because it is cheap and oil-only) | long OILCash from Thursday's close to Friday's close; short from Friday's close to Monday's close; XM spread and swaps. Compared with random 1-day windows | OILCash D1 2010-2026 |

## Robustness addendum for #2 (written after the first run, before any robustness run)
First run: +0.127R per trade vs +0.066R for random entries with the same exits (14,564 trades, overlapping heavily).
It must also show: (a) luck score with trades grouped by month (t >= 3); (b) beats random entries in most years and in
2016-26; (c) holds with contraction 0.4 / 0.6, a 2R target, and without the momentum-rank filter; (d) a 10-slot portfolio
(10% per stock, strongest 12-month return first) vs holding the same 503 stocks equally and SPY, investing bar (better Sharpe,
smaller worst drop, CAGR within 1%/yr). Survivor-only universe: even a pass here is a "watch" until checked on point-in-time members.
