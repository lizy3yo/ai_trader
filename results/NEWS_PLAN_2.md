# News direction — everything left to try (plan, 2026-11-22, nothing run yet)

Round 1 (`results/news/summary.txt`) showed the simple ideas fail: follow the first spike, fade it,
30-minute breakout, pre-release drift. These are the deeper ideas. All use 2016–2026 data (clock
verified), the 11 standard markets, real XM spreads (+ a 2x / 3x spread stress for anything traded
within 15 minutes of a release), one-try final exam on 2025-2026 data held back from the search.

| # | Idea | Why it could work | Exact test | Data | Feasible? |
|---|---|---|---|---|---|
| 1 | **Big surprise continues, small one reverses** | A huge reaction = a real surprise that big funds keep buying for hours; a small one is noise | Size of the release bar in daily-ATR units; split into 5 groups; follow vs fade per group, exit 1h / 4h / 16:00 | have | yes |
| 2 | **Markets agree → continue** | If EURUSD, USDJPY, gold and the S&P all read the news the same way (e.g. strong dollar + gold down + S&P down), the move is "real" | Agreement score of the first 15/60 minutes across 6 markets; trade only full-agreement events, in the agreed direction, on each market | have | yes |
| 3 | **With the trend only** | A surprise that pushes WITH the bigger trend keeps going; against it, it fails | Follow the release bar only when it points the same way as the daily 50/200 trend; exit 16:00 / next day | have | yes |
| 4 | **Next-days drift** | Funds rebalance over days after a big Fed/CPI surprise | Release-day direction → hold 1, 3, 5 days | have | yes |
| 5 | **Fed press-conference reversal** | The 14:00 statement move is often reversed by Powell's 14:30 press conference | Direction 14:00–14:30 vs 14:30–16:00; fade at 14:30 | have (M15) | yes |
| 6 | **Pre-release straddle** | Buy-stop and sell-stop placed before 08:30 catch the explosion either way | Orders ±0.3/0.5 daily ATR from the 08:29 price, first one fills, other cancelled; stop at the opposite order, target 2R; 3x spread + slippage stress | have | yes, but fills during the spike are the weak spot |
| 7 | **Real surprise (actual vs forecast)** | The direct cause of the move: jobs/CPI above forecast → dollar up | Needs the consensus forecast history. Actual numbers are free (FRED/ALFRED); forecasts are not freely archived | **missing** | only with a forecast source (investing.com / ForexFactory history would need your OK to collect) |
| 8 | **Fed statement wording (hawkish vs dovish)** | Word changes vs the previous statement predict the reaction | Fetch every FOMC statement 2016–2026 from federalreserve.gov, score the change (word lists), compare with the 14:00–16:00 move | can fetch | yes, but slow; the price usually moves before a person can read it |
| 9 | **Volatility squeeze before news** | A very quiet market before the release breaks harder, and in the pre-trend direction | Range of the 3 days before vs normal; condition ideas 1–3 on it | have | yes |
| 10 | **Machine-learning combo** | Combine 1, 2, 3, 5, 9 + event type + market into one model | Walk-forward (train on past years only, test the next year), predict the 1h/4h direction; compare with a coin | have | yes; the biggest overfitting risk, so judged only on the walk-forward years |

## Honest limits
- Speed: anything inside the first minute is out of reach (big firms react in milliseconds; our data
  is 15-minute bars, and XM spreads widen at the release).
- Many ideas are tested together, so a single "good" result needs t >= 3 AND the held-back final exam.
- Even a real edge here is small: ~25 events a year (12 jobs, 12 CPI, 8 Fed), so it would be a
  side income booster, not a salary.
