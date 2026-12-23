# What works — master log (updated 2026-12-22, after round 118)

After 21 research rounds and 50,000+ tested setups (gold, silver, BTC, ETH, S&P 500, Nasdaq,
10 other indices, 7 FX majors, 735 US stocks, 30+ YouTube strategies), these are the only
things that held up. All results use XM's real spreads and swaps. This is information from
backtests, not financial advice.

**Pass mark:** practice years profitable → quiz years profitable → luck score (t) ≥ 3 →
beats random entries → survives +50% spread → nearby settings also work → **one-try final
exam on hidden recent data**.

---

## 1. Monthly index investing (S&P 500): ✅ WORKS (investing, not trading)

| | |
|---|---|
| What | Put the same amount into an S&P 500 index fund every month and never sell |
| Our data (US500, Aug 2011 → Nov 2026, price only) | **$200/month: $36,800 paid in → about $102,000 (2.8x)** |
| Same with $820/month (≈ $27/day) | $150,880 paid in → about $419,600 |
| Index growth | 13.2%/yr price + about 1.5–2%/yr dividends (long-run history ≈ 10%/yr) |
| Worst drop along the way | −34% (you must keep buying through drops) |
| Skill needed | None. No strategy, no screen time |
| Source | `tools/video_r21_invest.py` → `results/video_r21/invest.txt` |

Note: the "presidential cycle" timing trick did **worse** than just holding (+97% vs +188%,
2014–2024).

---

### Investing alternative found by the YouTube hunt (2026-11-26)
Walk-forward max-Sharpe portfolio of QQQ, SPY, GLD, VNQ, TLT (weights re-picked each January from the past 3
years only, max 35% per fund; video yJAKpqx0kvg by AlgoVantages): 2008-2026 **10.8%/yr like the S&P but worst drop
-29% vs -52%** (Sharpe 0.94 vs 0.76); passes in 26 of 32 settings and in both halves on risk. Most of the gain is gold
diversification. Needs an ETF broker (not XM). `tools/yt_batch3_test.py`.

Risk parity with a volatility target (batch 18, Perspicium Analytics, https://www.youtube.com/watch?v=AQV4B8jR9Rw): each month
weight SPY, TLT, GLD inverse to their 60-day volatility and scale the whole portfolio to 10% yearly volatility (max 2x, borrowing
at the T-bill rate). 2007-2026: **10.8%/yr, worst drop -21%, Sharpe 0.95** vs SPY 10.6%, -55%, 0.73 and 60/40 8.4%, -30%. Survives
7 of 10 checks (12% target, 20-day window, 1.5x cap, +1.5% borrowing cost, no gold); trails SPY in the 2017-26 bull run (10.3% vs
14.1%/yr). Same idea as the max-Sharpe portfolio above (stocks + bonds + gold, sized by risk). Needs an ETF broker with margin.
`tools/yt_batch18_test.py`, `yt_batch18_robust.py`.

### Bond seasonal found by the YouTube hunt (2026-11-26, batch 12)
TLT end-of-month long (Quantified Strategies, https://www.youtube.com/watch?v=pgZaqAC7_ks): buy TLT at the close of the 4th-last
trading day of the month (the 7th-last day works too: 4.9%/yr, t 3.8), sell at the month's last close. 2002-2026: 292 trades, +0.30%/trade, t 3.8, 61% win, **3.5%/yr while
invested only 14% of the time, worst drop -13%** (holding TLT: 3.5%/yr, -48%). Robust: 3rd/5th-last day t 3.3-3.7, IEF t 4.2,
beats 99.9% of random 4-day windows, 2016+ still positive; no effect on 1-3y bonds (SHY). The "short into day 7" half is fragile
(t 1.5-2.2) - use the long half only. Small but uncorrelated; needs an ETF or bond-futures broker (not XM). `tools/yt_batch12_test.py`.

## 2. Trading strategies that passed

### ✅ A. S&P 500 daily dip-buyer: the only fully PROVEN strategy
| | |
|---|---|
| Config | `config_us500_rsi2.yaml` (US500Cash, daily chart) |
| Entry | Buy when RSI(2) < 15 (the S&P had a sharp short dip) |
| Exit | Close above the 3-day average, or RSI(2) > 70, or after 10 days |
| Stop | 3 × ATR disaster stop. Longs only (shorts failed everywhere) |
| Final exam (hidden 2023-09 → 2026-11) | **PASS**: 65 trades, +0.108R/trade, luck score 3.05, beats random (p 0.000) |
| Whole history 2011–2026 | 292 trades, **73% wins**, profit factor 1.88, max drawdown 4.9% (at 1% risk) |
| Speed | ~1–2 trades/month, holds 1–10 days |
| Weak spots | Losing year 2018, flat 2020/2022; only works on the US S&P (failed on 10 other indices) |
| Lower timeframes (`results/RSI2_LOWER_TF_PLAN.md`, 2026-11-28) | Exact rule on 1-hour and 4-hour bars, 7 FX majors + gold + BTC + US500 + US100, XM spread + swaps: 0 of 22 pass (1-hour all lose, 4-hour best +0.002R). Daily control: US500 +0.056R, US100 +0.061R (t 2.0-2.2), FX / gold / BTC lose |
| $500 at 5–10% risk | ≈ $500 → $1,700 over 15 years (~8.5%/yr) |

### 🟡 B. Gold trend breakout: strong, but no clean final exam
| | |
|---|---|
| Config | `config.yaml` (GOLD, 1-hour chart) |
| Entry | Buy when price breaks the highest high of the last 360 hours (~3 weeks), only above EMA(400), 09:00–23:00 server time |
| Exit | Stop 3 × ATR, target 5 × ATR. Longs only |
| Evidence | Passes every automatic check (luck score 3.17, beats random p 0.000); profit factor 1.6 / 2.0 / 2.15 over 25 years; ~48% wins |
| Weak spots | Profits come mostly from big gold rallies (2020, 2024, 2025); flat 2021–24; its test years were already seen, so no clean exam |

### 🟡 C. Japan 225 daily pullback: passed, but on very few trades
| | |
|---|---|
| Config | `config_jp225_pullback.yaml` (JP225Cash, daily chart) |
| Entry | Buy when RSI(3) < 10 and price is above EMA(200) |
| Exit | Close back above the 5-day average, or after 20 days; 3 × ATR disaster stop |
| Final exam | PASS but weak: only 11 trades, +0.161R, luck score 1.27 |

### ❌ D. Nasdaq lead: FAILED the 2016-2026 test (2026-11-27)
| | |
|---|---|
| Rule | "Gold Scalping" video entry (1-hour + 15-minute trend, 15-minute zone, 1-minute sweep + close back) on **US100Cash**, with the usual exits: stop 1.5 × ATR(15-minute), target 1.5 × stop, EMA200 direction, flat 16:00 NY |
| Result | 341 trades, +0.223R/trade, luck score 3.4, positive in all 9 stop/target settings and every month Jul–Nov 2026 |
| Why not proven | Only 4 months of data; best of ~900 combinations; loses on the S&P 500 |
| Recheck 2026-11-24 | `results/NASDAQ_LEAD_CHECK.md`: code clean (no look-ahead); best of 1,782 combinations (luck alone
  gives a best score ~3.9, it has 4.0); per-day luck score 2.3; loses on 10/11 markets incl. S&P. Fresh days Nov 12–23:
  +0.25R on 38 trades (S&P also +0.26R those days → likely market conditions) |
| Next step | Demo forward test, ~60 trading days; keep if avg > +0.05R and per-day luck score >= 2 |
| Demo bot (2026-11-27) | `bot/strategies/nq_lead.py` + `config_nq_lead.yaml` (US100Cash M1, magic 620073, $500 at 2%, one position at a time), launcher `run_nq_lead.bat`. Bot backtest Aug 27 - Nov 27 2026: 161 trades, PF 1.23, $500 -> $731; 83% of its trades match a research entry with the same result (+0.18R both); live-window signals match the backtest 24/25. Unseen days since Nov 13: 23 trades, +0.07R (Nov 24-27: 6 trades, +4.0R) |
| Long-history test (2026-11-27) | **FAIL.** MT5 now serves US100 1-minute bars from 2016. XM's real spreads: -0.58R per trade (2016-17); today's cost level: -0.13R (2016-24, every year negative) and -0.06R (2021 - mid-2026, per-day luck -3.2). The Jul-Nov 2026 result was a short good phase. Not for real money. `results/NASDAQ_LEAD_CHECK.md` |

### 🟡 E. Nasdaq volatility breakout: the one day trade that held up (2026-11-27, demo test next)
| | |
|---|---|
| Rule | US100Cash, NY cash session: buy level = 09:30 open + 0.5 x yesterday's session range, sell level = open - 0.5 x range; first touch -> trade (one a day); stop at the 09:30 open; no target; flat 15:55 NY |
| Evidence | XM 1-minute bars 2017-2026 with recorded spreads: +0.12 x risk per trade, per-day luck score 4.4, **every year 2017-2026 positive**; k 0.3-0.7 all t >= 3.3; double spread t 3.4; bot-style fill t 4.1 (with double spread t 3.1); longs and shorts both positive; US500 confirms (t 3.1). 2025-26 exam (never tuned on) +0.12 to +0.14R |
| Bot | `config_nq_vbo.yaml` (strategy `nq_vbo`, magic 620074), launcher `run_nq_vbo.bat`; bot backtest 1,889 trades +0.113R t 3.4; live signals match 25/25 |
| Money at 2% (2021-26) | ~16 trades a month, 56% of months up: ~$21/month on $500, $43 on $1,000, **$107 on $2,500**, $214 on $5,000 (worst month about -4x the average) |
| Weak spots | Picked after the round-2 search gates (formally a watch item); US30 shows nothing; 2017 and 2025 were thin years |
| Other indices (`results/VBO_EXPAND_PLAN.md`, `results/daytrade/vbo_multi.txt`) | Same rule unchanged on 11 XM indices: only **US100 and US500** pass (US500 +0.085 x risk, t 3.2; bot `config_spx_vbo.yaml` +0.074R, t 2.5); GER40 t 2.6 but negative in 2023-24; JP225 t 1.4; UK100, FRA40, EU50, AUS200, HK50, CA60, US30 flat or losing |
| Sibling day trades re-measured vs their real stops (`results/DAYTRADE_REMEASURE_PLAN.md`, `results/daytrade/remeasure.txt`, 2026-11-28) | Opening-range breakout held all day: flat everywhere (US100 / US500 about 0, gold negative). Noise-area breakout (Zarattini): US100 30-min x1.25 positive in all three periods (+0.18 / +0.27 / +0.18 x risk) but weak (luck score 1.7 / 1.6 / 0.7, under the 3 bar), barely survives double spread (+0.03) and moves with the breakout (corr 0.55) -> watch item only; US500 and gold fail. Nothing joins |
| Crypto 24-hour version (`results/CRYPTO_VBO_PLAN.md`, 2026-11-28) | BTC + ETH, server day 00:15-23:45: strong in 2017-22 at today's spread (k 0.7 long +0.25 x risk, t 3.9) but ~0 in 2023-24 (+0.03) and 2025-26 (+0.01), loses with a late fill / double spread -> FAILED. US single-stock CFDs not tested: XM spread 0.6-0.8% of the price |
| Re-arm after a stop (`results/VBO_REARM_PLAN.md`, 2026-11-28) | Up to 3 trades a day adds ~3.7 trades/month: US100 extra trades positive in all periods (+0.08 / +0.12 / +0.17) but weak (build t 1.1) -> watch; US500 extra trades lose in 2017-22 (t -2.9) -> FAILED, bot stays one trade a day |
| Tailored model (`results/ML_WALKFORWARD_PLAN.md`, 2026-11-28) | Gradient boosting on 25 facts, 14 markets, 30-minute bars, trained only on past years and traded blind 2019-24: all 9 settings lose after spread (-0.01R to -0.07R, 2.5-26 trades a day). Small real signal before costs (+0.09-0.14 ATR) but below the spread -> FAILED |
| Scalping + daily target / max loss (`results/SCALP_DAILYSTOP_PLAN.md`, 2026-11-28) | All 59,556 round-3 scalping setups x 16 daily target / max-loss combinations on the 14 markets. First pass showed 241 pooled survivors, but that was look-ahead (the stop 'knew' results of trades still open). With real exit times 0 pass; the daily stop changes the average setup by 0.000R -> FAILED. Keep it as a safety rule, not an edge |
| Session EMA / confluence system (`results/SESSION_EMA_PLAN.md`, 2026-11-29) | EMA 9/21 or 20/50 cross + 1h EMA50/200 trend + main-session window + ADX + ATR stop + 1.5-2R target + spread cap + daily quota (stop after 1 win / 2 losses), and a 7-signal vote version (trend, EMA, VWAP, prior-day high/low, opening range, Donchian, RSI), 11 standard markets + pooled: 1,400 setups, 0 pass BUILD. Average -$0.70 (EMA) / -$0.64 (vote) a trade at $10 risk; the quota changes it by about $0 -> FAILED |
| Breakout + day-trader filters (`results/VBO_FILTER_PLAN.md`, 2026-11-29) | 9 classic filters (Crabel NR20 / NR4 / inside day, 50 / 200-day trend, hot / calm market, with / against yesterday) on the US100 + US500 volatility breakout: 0 better in all periods on both indices -> FAILED. Closest: trade only hot markets (ATR20 > ATR100), better on US100 everywhere, misses on US500 2023-24 by $0.05 a trade -> WATCH on demo |
| Gold by session (`results/GOLD_SESSION_PLAN.md`, 2026-11-29) | Long gold in Asia (18-03 / 20-03 NY), Asia + London (18-08), London (03-08), short in New York (08-16:55), with / without a 200-day filter, vs random hours of the same length: 0 of 10 pass. All lose in 2017-22 (-$0.06 to -$0.30 a trade at $10 risk); 2023-26 gains match random hours (gold's bull market) -> FAILED |
| Breakout exits (`results/VBO_EXITS_PLAN.md`, 2026-11-29) | 11 exit styles on the US100/US500 breakout (targets 1-3R, breakeven, trailing, half stop, 12:00/14:00 exit, VWAP exit): 0 pass on both indices. Hold-to-15:55 is already best: the money is in a few trend days a month |
| Breakout overnight hold (`results/VBO_OVERNIGHT_PLAN.md`, 2026-11-29) | Keep strong winners past 15:55 (to next open / 10:00 / next close), XM swap: 0 of 4; the overnight leg is noise (t -1.5 to +1.6) and no better than holding any breakout day |
| Breakout in other sessions (`results/VBO_SESSIONS_PLAN.md`, 2026-11-29) | Same rule at the Europe (03:00) and Asia (Tokyo) opens on US100/US500: 0 of 4, all lose 2017-22 (-$0.23 to -$1.20 a trade). The edge is the New York cash open only |
| Market Reader, adaptive open-type day trader (`results/MARKET_READER_PLAN.md`, 2026-11-29) | Reads the first 30 minutes (Dalton open types) and picks buy/sell and follow/fade/breakout: US100 +$0.61, US500 +$0.95 a trade in 2017-22 but t 1.0-1.6 (needs 3) -> fail. Open-drive follow alone +$2.1 a trade 2017-24, US500 -$1.45 in 2025-26 |
| Breakout pyramiding (`results/VBO_PYRAMID_PLAN.md`, 2026-11-29) | Add an equal unit at +0.5R / +1R / +2R with the stop to breakeven: US100 $18 -> $23-27 a month but worst drop -$152 -> -$234 to -$281, worse risk-adjusted in 2023-26; 0 of 3. Same as risking more |
| Intraday round 5, literature ideas (`results/INTRADAY_R5_PLAN.md`, 2026-11-30) | Limit-order VWAP-band fades (liquidity provision), Osler round-number reject / break, Heston-Korajczyk-Sadka half-hour periodicity; 11 standard markets, 1-minute XM spreads: 0 of 276 even positive in 2017-22 (-$6 to -$16 a trade at $33 risk). Before costs: limit fades still lose (adverse selection, worse than market orders), round numbers lose, periodicity +0.02R vs a ~0.24R spread -> FAILED |
| Intraday round 6 (`results/INTRADAY_R6_PLAN.md`, 2026-11-30) | Meta-labeling the US100/US500 breakout with walk-forward ML (gradient boosting, logistic): removes good trades in 2019-22 ($62 -> $26 a month on US100) -> breakout stays unfiltered. Overnight-range breakout / fade on 4 US indices + gold: 0 of 30 (US100 breakout +$6.80 a trade but t 1.4). Intraday index pairs (US100/US500, US30/US500, US2000/US500, GER40/EU50): -$9 to -$12 a trade -> FAILED |
| Round 7 (`results/INTRADAY_R7_PLAN.md`, 2026-11-30; scope gold + 7 majors + BTC + ETH) | Bitcoin 'CME gap fill' (trade toward Friday's CME close): gaps fill only 31-47% of the time before the stop, -$5 to -$16 a trade, 0 of 5 years up, ETH too. Weekly opening-range breakout (Crabel), 10 markets: 0 of 33 -> FAILED |
| Round 8 (`results/ROUND8_PLAN.md`, 2026-11-30; gold + 7 majors + BTC + ETH) | Crypto weekend-gap continuation (2025-26 only): BTC -$5 to -$9 a trade -> gaps are noise. Variance-ratio regime switch (breakout when trending, fade when choppy), H1/H4: 0 of 22, worse than either rule alone. Market intraday momentum into the gold / FX futures settlement and the crypto daily close: 0 of 44 (XM BTC spread near 00:00 UTC very wide) -> FAILED |
| Round 9 (`results/ROUND9_PLAN.md`, 2026-11-30) | 8-lookback Keltner trend ensemble (1h + 4h) on gold / BTC / ETH: worse than the current bots ($15 vs $97 a month in 2017-22; 1-hour parts lose, only 4-hour crypto earns = existing edge). Gold/silver ratio mean reversion: loses 2017-22. Walk-forward gradient boosting on 4-hour bars, 10 markets: 0 of 22 -> FAILED |
| Round 10 (`results/ROUND10_PLAN.md`, 2026-11-30) | Risk overlays on gold trend + BTC/ETH Keltner (vol targeting, equity-curve filter, inverse-vol allocation, 10% drawdown brake): 0 of 4 beat fixed $33 risk on Sharpe AND dollars at equal drawdown in both 2017-22 and 2023-24 (brake closest) -> keep fixed 2% |
| Round 11 (`results/ROUND11_PLAN.md`, 2026-11-30) | Crypto Keltner entry / exit variants (pullback limit entry, spread-aware entry, chandelier exit, EMA 12 / 48 exits): 0 of 5 beat the original rule on both BTC and ETH -> rule unchanged |
| Round 12 (`results/ROUND12_PLAN.md`, 2026-11-30) | NEW DATA (Binance funding from 2019, Deribit DVOL from 2021). Funding-crowding contrarian 0 of 4; DVOL fear-spike / volatility-premium longs 0 of 6 (fail 2021-22, pass 2023-24). **2 filters on the crypto Keltner bots pass the gates**: skip entries when funding is in its top 10% of 90 days (2025-26 avg +0.14R -> +0.17R, +$3.5/mo, skips 3 trades) or DVOL is in its top 20% of 60 days (+0.14R -> +0.21R, +$6.3/mo). Small: funding filter's skipped trades lost in 2023-24 / 2025-26 at every threshold 0.85-0.95 (random-skip p 1-7%) but broke even in 2020-22; DVOL filter weaker (p 18-39%). Bots NOT changed |
| Round 13 (`results/ROUND13_PLAN.md`, 2026-11-30) | Exam-only test of the 2 best DVOL longs from round 12 (picked from 2023-24): 2025-26 C1 -0.02R, C2 +0.09R t 0.5 -> 0 pass; buying crypto fear worked in the 2023-24 bull market only |
| Round 14 (`results/ROUND14_PLAN.md`, 2026-11-30) | Month-end 4 pm London fix hedging flow on the 7 majors (equity month-to-date signal, 3 windows x 2 thresholds): 0 of 6 (BUILD -0.10 to +0.04R). Crypto funding-settlement hour (08:00 / 16:00 UTC): 0 of 4, -0.8R a trade both ways = XM's ~0.27% crypto spread vs a 0.45% typical 1-hour move -> no 1-hour crypto trades on XM |
| Round 15 (`results/ROUND15_PLAN.md`, 2026-11-30) | FX cross-sectional momentum (L 1/3/12 months): 0 of 3, -$3 to -$6 a month. Monthly time-series momentum on the 10 markets: 0 of 2 (only ETH's 2017 run earns). Gold around the London AM / PM auctions: 0 of 4, -0.05 to -0.27R a trade |
| Round 16 (`results/ROUND16_PLAN.md`, 2026-11-30) | Home-currency time of day (Ranaldo 2009) on 6 majors: 0 of 2 (-0.12R and -0.06R a trade, every pair negative). Gold catching up with a fast EURUSD move (minute lead-lag, 5 / 15 min holds): 0 of 2 (-0.46 / -0.26R) |
| Round 17 (`results/ROUND17_PLAN.md`, 2026-11-30) | Dollar-trend filter (synthetic DXY vs EMA 20/50/100) on the gold trend bot: 0 of 3 (better average trade, fewer dollars). Weekend-gap fade on gold + 7 majors: 0 of 3 (-0.13R a trade) |
| Round 18 (`results/ROUND18_PLAN.md`, 2026-11-30) | Funding / DVOL exits on the crypto Keltner bots: 0 of 3 (crowded-funding exits halve the money). Gold trend bot trade management (chandelier, 8-ATR target, break-even, 120-bar time exit, EMA100 exit): 0 of 5 -> both bots unchanged |
| Round 19 (`results/ROUND19_PLAN.md`, 2026-11-30) | The 2 passed daily dip-buyers (S&P RSI(2), Japan RSI(3) pullback) replicated unchanged on gold, BTC, ETH and the 7 majors: 0 pooled, 0 of 20 single markets (BUILD -0.03R / +0.02R) -> dip-buying is an index-only edge |
| Round 20 (`results/ROUND20_PLAN.md`, 2026-11-30) | Pyramiding on the crypto Keltner bots: P1 (+2 ATR add-on) / P2 (+2, +4) / P3 (second breakout) fail the gate on the Sharpe part only; at equal worst drop P1 earns $101.9 vs $82.9 (2017-22) and $92.0 vs $75.1 (2023-24), add-ons +1.10 / +0.89R |
| Round 21 (`results/ROUND21_PLAN.md`, 2026-11-30) | **Follow-up exam 2025-26: crypto pyramiding P1 and P2 PASS** (P1 $38.7 vs $17.2 a month raw, $25.9 at equal drop, Sharpe 0.47 vs 0.32, add-ons +0.50R). Robust to the trigger (+1.5..+3 ATR), both coins, random-timing control loses. Deeper drop at $33 a unit (2025-26 -$810 vs -$542) -> use ~$23 a unit for today's drop. Gold pyramiding fails |
| Round 22 (`results/ROUND22_PLAN.md`, 2026-11-30) | Own design: the proven long breakouts mirrored to the SHORT side (crypto Keltner breakdown, with / without a 200-day or EMA200 bear filter; gold 360-bar breakdown, with / without a 200-day filter): 0 of 5. Crypto shorts earn only in the 2018 crash (+$960-1,150) and lose in 2019-21 and 2023-24; adding them to the long bots lowers $/month at equal drawdown (e.g. $46-78 vs $75-83) |
| Round 23 (`results/ROUND23_PLAN.md`, 2026-11-30) | Own designs: volatility-expansion long (gold's rising-vol-when-rising effect; rv5 > 1.3 x rv60 and up 5 days): gold -0.01R, no better than random; BTC + ETH +0.16R t 2.0, beats 94% of random (needed +0.20R and 95%) -> fail. Friday weekend-squaring fade and London lunch reversal on 7 majors + gold: -0.15 to -0.25R a trade, every market, every year (XM spreads ~0.15-0.2R of these windows) -> 0 of 7 |
| Round 24 (`results/ROUND24_PLAN.md`, 2026-11-30) | Own designs: US-dollar basket trend (all 7 majors traded as one dollar bet, Keltner 24/2 and 50/2.5) -0.21 / -0.24R in 2017-22; gold/silver ratio trend (gold vs silver, both directions) -0.47 / -0.82R (ratio breakouts snap back) -> 0 of 4 |
| Round 25 (`results/ROUND25_PLAN.md`, 2026-11-30) | Own design: crypto volume ignition (4h tick-volume burst + strong up bar above EMA24, Keltner-style exit): +0.68R but monthly t 1.9 and only 88% vs random entries (random longs above EMA24 with the same exit make +0.33R); hurts the Keltner bots in 2023-24 -> 0 of 2. FX carry ruled out analytically: XM keeps 1.0-3.2%/yr per side in swap markup (USDJPY 3.2%), more than the G10 carry premium |
| Round 26 (`results/ROUND26_PLAN.md`, 2026-11-30) | **Crypto "second leg" as its own bot: FOLLOW-UP PASS.** Buy BTC/ETH only once a Keltner breakout is +2 ATR in profit (the round 20 add-on, no first unit held). $56.0 / $53.9 / $21.5 a month (2017-22 / 2023-24 / 2025-26), worst drop -$192 / -$148 / -$268, Sharpe 1.15 / 1.37 / 0.72 vs the Keltner bots' $82.9 / $75.1 / $17.2 with -$278 / -$338 / -$542. Correlation with the Keltner bots +0.92-0.96 -> an alternative to them, not extra money. 2025-26 profit rests on 5 trades |
| Round 27 (`results/ROUND27_AUDIT.md`, 2026-11-30) | **Engine audit** (own checks + independent code review). Fixed 2 swap bugs in `tools/round7.py`: gold/silver/FX swaps were not scaled by price (gold long charged 23%/yr in 2017 instead of 7%) and rollovers were dated one day early. Also: 2017-21 gold/crypto spreads were 3-20x today's (BTC 0.8-1.3% of price in 2018-20, today 0.065%). Re-ran rounds 7-26 and the gold/BTC/ETH scalping searches (19,809 setups) at today's costs: **no failed idea becomes a pass**; 11 of the 18 round 22-25 ideas lose or make ~0 in 2023-24 even with zero costs. The passing bots get better: crypto Keltner $82.9 -> $93.8 a month (2017-22), gold trend $5.1 -> $11.4, second leg $56.0 -> $66.1 (t 3.14, drop -$138). Round 20 pyramiding loses its 2017-22 Sharpe step at today's costs. From round 28: judged at today's costs + 1.5x spread check |
| Round 28 (`results/ROUND28_PLAN.md`, 2026-12-01) | **High reward-to-risk (1:10 / 1:20 / 1:30 / 5R-trailing runner), 96 candidates** (squeeze box, trend pullback with a small trigger, 20/55-day breakout with a 0.25-ATR stop, ICT-style stop-hunt reversal; FX / gold / crypto). **1 real pass: crypto 20-day breakout, 0.25-ATR stop, 30R target** - $322 / $170 / $215 a month at $33 a trade (2017-22 / 2023-24 / 2025-26), win 16% / 8% / 12%, but worst drop -$1,122 / **-$1,882** / -$1,150 and up to 46 losses in a row; passed random timing (95%) and 2023-24 (t 1.01) at the edge, neighbours fail, ~5 trades a period make the profit -> demo-only at ~$7 a trade (~$37-70/month). Crypto squeeze-box runner passes on paper but made $7/month in 2025-26. All FX and stop-hunt setups lose (spread = 18-56% of a tight FX stop, 5% on gold); gold tight-stop breakouts = watch (91 trades). Bots NOT changed |
| Round 29 (`results/ROUND29_PLAN.md`, 2026-12-01) | **Can we predict the big moves? (small stop, 10R / 20R / 30R / runner)** Every hour close 2017-26 on gold, 7 FX majors, BTC, ETH, both directions, stop 0.10 or 0.25 x daily ATR (2.6 million simulated trades), 24 predictors (time, news, quiet/busy, momentum, location vs 20/55-day highs, volume); a tree model per group trained on 2017-22 scores 2023-24, retrained on 2017-24 scores 2025-26. **0 of 24 pass.** Without prediction the target comes first LESS often than a coin toss (10R: FX 5.7%, gold 8.4%, crypto 8.2% vs 9.1%) because the spread is a big part of a tiny stop. The model ranks hours only a little better than chance on unseen years (AUC 0.49-0.76; its best tenth of hours hits 1.2-1.5x as often - FX 8.0%, crypto 7.5% at 10R, still under the 9.1% break-even); in-sample 2017-22 looked great (+0.8 to +6.6R a trade) = memorising the past. Gold made money in 2025-26 (+$298/month at 10R) but lost in 2023-24, and every gold hour was profitable in 2025-26 without any model (gold rally). Closest: gold 0.25-ATR stop 10R (+0.23R / +0.39R, t 0.81) and FX 0.25-ATR 20R (+0.67R / +0.16R, t 0.97, 3 of 7 markets). Extra (not a gate): entering at the Fed-decision minute hit 10R 12-13% on gold / crypto (79 Fed days), but minute data cannot show news slippage -> not trusted. Bots NOT changed |
| Round 30 (`results/ROUND30_PLAN.md`, 2026-12-01) | **Catch the big move, predict when it ends, reverse.** A tree model (37 predictors incl. 'is the move tired?': swing leg size / age / pull-back, RSI hourly + daily, days in a row, distance from EMAs and 20/55-day highs + lows) predicts at every hour which comes first, up or down k daily ranges (k = 0.5 / 1 / 2); traded as a bet (k target / k stop), always-in stop-and-reverse, and confident-only with model exit; walk-forward 2017-22 -> 2023-24, 2017-24 -> 2025-26; FX / gold / crypto. **0 of 27 pass.** With hindsight the money is there (perfect timing of 1-day-range swings ~$430-640 per market a month at $33), but on unseen years the direction calls are a coin toss: FX 49-53%, crypto 48-51% right (vs 59-80% on the years it learned from); gold 54-59% only because gold rose (up first in 56-65% of hours). FX systems lose $15-440 a month, crypto -$115 to +$47, gold +$1 to +$46 (best t 1.81) -> FAILED; the 'reverse now' signal is a coin flip too. Bots NOT changed |
| Round 31 (`results/ROUND31_PLAN.md`, 2026-12-01) | **Four new ways to predict the big move + WHEN it comes.** Direction of the next 1-ATR move by chart-shape matching (200 most similar past charts), a neural net on raw hourly bars, a whole-market model (all 10 markets + US-dollar basket), and their average; timing model (1-ATR move within 8 hours) traded with a 0.25-ATR straddle; walk-forward, FX / gold / crypto, 39 candidates. **Direction stays a coin toss on unseen years** (FX 49-51%, crypto 49-52%, gold 53-58% < 'always up'). **Timing IS predictable** (flagged hours: fast move 18-23% vs 4-7%, AUC 0.73-0.82) **but the straddle does not pay** (-0.11 to +0.07R). 1 pass on the gate: gold neural-net 1:1 bet, $55 / $25 a month (t 2.99 / 1.08) - but simply buying gold made $21 / $31 a month, so it is the gold rally, and the 0.01-lot minimum risks ~$81 with a 1-ATR stop in 2025-26 (76% of trades too big at $33) -> watch only. Bots NOT changed |
| Round 32 (`results/ROUND32_PLAN.md`, 2026-12-01) | **Storm score (round 31 timing model) chooses when trend systems enter**, direction from price. KELTNER-4H and DONCHIAN-1H on 10 markets both ways + the live gold / BTC / ETH bots' own backtest trades; filters STORM-ONLY (top 30% hours) and NOT-CALM (skip calmest 30%). **0 of 6 pass.** Consistent hint: entries in the calmest third of hours lose on unseen years (Keltner -0.10 / -0.16R, Donchian -0.04 / -0.19R a trade) while storm-third entries make +0.03 to +0.07R. Near miss: Keltner STORM-ONLY ($/month at equal drop -$18 -> +$41 and +$20 -> +$71) fails only the random-filter step (85% / 88%). Live bots: 77-80% of entries are already in storm hours; the filter helped 2023-24 (+0.53 -> +0.73R) but not 2025-26 -> watch only. Bots NOT changed |
| Round 33 (`results/ROUND33_PLAN.md`, 2026-12-01) | **Fade 20-hour stretches (z >= 2 or 1.5) only in hours the timing model calls calmest** (target the 20-hour average, 0.5-ATR stop, 8 hours), FX / gold / crypto: **0 of 6 pass.** Calm hours lose less than all / storm hours but still lose on unseen years (FX -0.06 to -0.09R, gold -0.01 to -0.06R, crypto -0.04 to -0.09R a trade; average win only +0.25-0.40R) -> FAILED |
| Round 34 (`results/ROUND34_PLAN.md`, 2026-12-01) | **Calm-predicted exits for trend trades** (take profit / get out / break-even stop when the timing model calls the coming hours calm) on Keltner 4h and Donchian 1h, 10 markets, paired with the normal exits: **0 of 6 pass** (paired gain -0.02 to +0.04R a trade, best t 1.39). Getting out in calm hours cuts the worst drop by 40-60% but does not add money reliably; on the live-bot look-alikes it lost in 2023-24 and helped in 2025-26 -> FAILED |
| Round 35 (`results/ROUND35_PLAN.md`, 2026-12-01) | **Storm-timed breakout on the trend side only** (buy stop 0.25 ATR above in an uptrend / sell stop below in a downtrend, in the timing model's storm hours; ~2R target), FX / gold / crypto, 12 candidates: **0 pass.** FX loses (-0.07 to -0.12R); crypto storm + EMA side +$62/month in 2023-24 (t 1.60) but +$6 in 2025-26; gold's 2025-26 gain equals the all-hours version (gold rally) -> FAILED |
| Round 36 (`results/ROUND36_PLAN.md`, 2026-12-01) | **Small stop (0.25 ATR), big target (10R / 20R / 30R / runner) at the first touch of last week's / last month's high or low** (round 28 engine and gates), FX / gold / crypto, 24 candidates: **0 pass.** Crypto weekly 20R passes 2017-22 ($220/month, t 3.94, beats random 96%) but fails 2023-24 (t 0.71); random-timing copies make +0.75R = crypto's trend, not the level. Gold weekly positive in 2023-24 only; FX loses -> FAILED |
| Round 37 (`results/ROUND37_PLAN.md`, 2026-12-01) | **The live bots' rules on the other markets, one side at a time** (Keltner 4h long/short on gold and FX; gold-bot Donchian 1h long/short on crypto and FX): **0 of 8 pass.** Donchian long on BTC+ETH passes 2017-22 ($54/month, t 3.35, beats random 98%) then fades (+0.09R t 0.49; $5/month in 2025-26); Keltner long on gold weak in 2017-22 (t 0.82); every FX version loses (only USDJPY longs positive in all periods) -> FAILED |
| Round 38 (`results/ROUND38_PLAN.md`, 2026-12-01) | **ETH vs BTC pair snap-back** (beta-hedged log spread, z >= 2 / 2.5 over 10 / 30 days, exit at z = 0, stop at 4, 10 days): **0 of 4 pass - loses strongly** (10-day: -0.61 / -0.48 / -0.31R a trade, t -5.8 / -4.3 / -3.3; -$64 to -$91 a month) and much worse than random timing (beats random 0-13%): ETH/BTC divergences keep going -> FAILED (mirror = round 39, post-hoc) |
| Round 39 (`results/ROUND39_PLAN.md`, 2026-12-01) | **Follow the ETH vs BTC divergence** (round 38 mirrored, post-hoc; 4 mirror + 4 fresh settings): **0 of 8 pass.** Positive in 2017-22 (+0.14 to +0.36R, beats random 100%) but loses in 2023-24 and 2025-26 in every setting; snap-back and follow both lose after 2022 -> round-trip cost ~0.31R a trade (two legs' spreads + both legs' swaps) exceeds the edge. ETH/BTC pairs closed -> FAILED |
| Round 40 (`results/ROUND40_PLAN.md`, 2026-12-01) | **Bounce after a panic hour / fade a panic spike** (>= 0.75 or 1 ATR in one hour on >= 3x normal tick volume; target half the move back, stop beyond the hour's extreme, 24 h): **0 of 12 pass.** Too rare (8-60 trades in 6 years per group); crypto bounces good in 2017-22 (+0.29R, beats random 99%) but -0.30R in 2025-26; FX loses in 2023-24 (-0.6 to -1.0R) -> FAILED |
| Round 41 (`results/ROUND41_PLAN.md`, 2026-12-01) | **Turn of the month, long gold / BTC / ETH** (last 1-2 trading days to day 2-3 of the new month): **0 of 4 pass.** Crypto strong in 2017-22 ($48/month, t 2.97, beats random 100%) but -$26/month in 2023-24 and ~0 in 2025-26; gold positive every period but tiny ($1-21/month, t 0.3-1.8) -> FAILED |
| Round 42 (`results/ROUND42_PLAN.md`, 2026-12-01) | **Opening-range breakout at 00:00 UTC** (60 / 120-minute range, day-end or 2x-range exit), FX / gold / crypto: **0 of 12 pass.** Crypto day-end versions pass 2017-22 ($169-206/month, t 3.1-3.3, beats random 100%) then lose ($-107 to -$294 a month in 2025-26): crypto's 2017-22 intraday momentum turned into mean reversion after 2022 (as in rounds 39-41). FX loses heavily; gold only up in 2025-26 -> FAILED |
| Round 43 (`results/ROUND43_PLAN.md`, 2026-12-01) | **Market Profile 80% rule** (open outside yesterday's 70% value area, 1 or 2 half-hour closes back inside, trade to the other side): **0 of 6 pass** - FX -0.10 to -0.14R a trade in every period, crypto and gold ~-0.1 to 0 -> FAILED |
| Round 44 (`results/ROUND44_PLAN.md`, 2026-12-01) | **Crypto breakout after the Friday 08:00 UTC options expiry** (24-hour pre-expiry range, OCO stop orders until Sunday, 2x-range target), weekly / monthly: **0 of 2 pass** - ~0R in every period -> FAILED |
| Round 45 (`results/ROUND45_PLAN.md`, 2026-12-01) | **Fade the 30-minute push into the daily 4 pm London fix** (7 FX majors, 0.10 / 0.15 ATR moves, 30 / 60-minute holds): **0 of 4 pass - loses strongly** (-0.14 to -0.21R a trade, -$170 to -$360 a month, no better than random timing) -> FAILED |
| Round 46 (`results/ROUND46_PLAN.md`, 2026-12-01) | **Crypto Keltner rule (long only) on 2 / 6 / 8 / 12-hour and daily bars**: **3 of 5 pass the gate (2h, 6h, 8h)** - 2017-22 $58-117/month (t 3.7-4.6, beats random 98-100%), 2023-24 $54-88, but 2025-26 only $5-11 a month. Monthly correlation with the live 4-hour rule 0.84-0.97 -> the same edge, no new income stream; confirms the live crypto bots are not a 4-hour fluke. Not added as a bot |
| Round 47 (`results/ROUND47_PLAN.md`, 2026-12-01) | **Gold bot's Donchian rule on 30m / 2h / 4h bars and with half / double the window**: **0 of 5 pass.** All positive in every period (2025-26 $15-70/month) but none beats random timing in 2017-22 (6-88%); the live 1h-360 rule's research copy: $11 / $24 / $33 a month, t 1.45, beats random 83% -> the gold bot earns mostly from being long gold in a rally, not from breakout timing. Not added |
| Round 48 (`results/ROUND48_PLAN.md`, 2026-12-01) | **Scale-out versions of the crypto 1:30 breakout** (half at 3R / 5R / 10R, half to 30R or a 5R-trailing runner), from round 28's trades: **0 of 5 pass.** Less pain (losing streak 12 vs 46, drop -$1,311 vs -$1,882 in 2023-24) but equal or less money at the same ~$400 drop ($86 / $27 / $74 vs $115 / $36 / $75 a month) and 2023-24 t < 1.0 -> FAILED; the 30R original stays the reference |
| Round 49 (`results/ROUND49_PLAN.md`, 2026-12-01) | **Crypto Keltner entries only when the other coin is above its own 4h middle line**: fail - removes only 3-5% of trades (they lose, -0.3 to -0.8R) but beats random filters only 78% / 92% -> no change |
| Round 50 (`results/ROUND50_PLAN.md`, 2026-12-01) | **200-day bear-market guard on the gold bot** (bot backtest trades 2013-2026): fail - in the 2013-16 gold bear the bot alone broke about even (+0.01R, ~$0/month, drop -$267); the guard made it -$2/month; in 2017-26 it smooths slightly ($17.4 -> $14.9/month, drop -$376 -> -$305) but costs money in 2025-26. No guard added; the gold bot stalls rather than collapses in a gold decline |
| Round 51 (`results/ROUND51_PLAN.md`, 2026-12-01) | **Crypto second leg (buy once a Keltner breakout is +2 ATR, own 3-ATR stop, exit with the breakout) on 2 / 6 / 8-hour bars**: **3 of 3 PASS.** 2-hour: $71 / $63 / $29 a month (t 4.13, beats random 100%, drop -$165 / -$246 / -$416) vs the 4-hour round 26 bot $61 / $58 / $14. Joining a move once it is under way works on every bar size; correlated 0.79-0.94 with the live crypto rule (not independent). Lot size OK (BTC 0.01 lot ~$23). Demo-bot candidate, needs the user's go-ahead |
| Round 52 (`results/ROUND52_PLAN.md`, 2026-12-01) | The crypto **second leg** (join a Keltner breakout once it is +2 ATR) on gold (long / short), the 7 FX majors (long / short) and crypto shorts, 2- and 4-hour bars: **0 of 10 pass.** FX loses both ways (FX short 2h $-8 / $-42 / $-55 a month); gold long 2h only +$7 / +$6 / +$3 (t 0.86, = gold's rally); crypto short 2h +$19 / +$11 / +$11 but t 0.95 (watch). Joining a move under way works only on crypto going up -> FAILED |
| Round 53 (`results/ROUND53_PLAN.md`, 2026-12-01) | **Crypto second leg at day-trading speed (1-hour, 30-minute bars) and a third leg (join at +4 ATR, 2h / 4h)**: **4 of 4 PASS.** **30-minute: $108 / $53 / $61 a month at $33 a trade** (661 / 286 / 240 trades, t 3.83, beats random 100%, x1.5 spread +0.33 / +0.09R, drop -$393 / -$533 / -$871), median hold 11 h (86% closed within a day), corr with the live 4h Keltner 0.51-0.77; BTC 0.01 lot ~$11. 1-hour $85 / $45 / $40. Third leg 2h $52 / $52 / $26 (same money as the 2h second leg). Demo-bot candidate (needs go-ahead) |
| Round 54 (`results/ROUND54_PLAN.md`, 2026-12-01) | Nearby settings for the 2-hour crypto second leg (add 1.5 / 3 ATR, stop 2 / 4 ATR, EMA 16 / 36, band 1.5 / 2.5, trailing exit): **9 of 9 pass all periods**, median $66 / $60 / $21 a month vs $71 / $63 / $29 -> ROBUST |
| Round 55 (`results/ROUND55_PLAN.md`, 2026-12-01) | Nearby settings for the **30-minute** crypto second leg (15 / 45-minute bars, add 1.5 / 3 ATR, stop 2 / 4 ATR, EMA 16 / 36, band 1.5 / 2.5, bars shifted 15 min): **10 of 11 pass all periods**, median $99 / $49 / $56 a month vs $108 / $53 / $61 -> ROBUST. Only 15-minute bars fail (spread: 2025-26 -$64 a month) |
| Round 56 (`results/ROUND56_PLAN.md`, 2026-12-01) | Crypto second leg with other base breakouts (Donchian 20-bar high, Bollinger 24/2, 12-bar momentum +3 ATR) on 30-minute and 2-hour bars: **6 of 6 PASS** (30-minute $108-133 / $46-61 / $44-51 a month) but monthly correlation 0.89-0.99 with the Keltner second leg - the edge is 'join a crypto up-move once it is 2 ATR under way', whatever the signal. Confirmation, not new money |
| Round 57 (`results/ROUND57_PLAN.md`, 2026-12-01) | Second leg on 30-minute / 1-hour bars for gold longs and crypto shorts: **0 of 4 pass.** Gold long 1-hour $8 / $25 / $23 a month (2017-22 t 0.82 - only the 2023-26 gold rally; watch); gold 30-minute $11 / -$2 / $59; crypto shorts noise (30-minute 2023-24 -$50 a month) -> FAILED |
| Round 58 (`results/ROUND58_PLAN.md`, 2026-12-01) | Buy 30-minute dips while the live 4-hour crypto Keltner trade is open (hold to the 4h exit / exit on the next push / deeper dips): **1 of 3 passes on paper.** DIP-HOLD $154 / $119 / **$4** a month (t 3.34; = the 4h trade bought twice, corr 0.82-0.96; loses at XM's old swaps) -> watch only; quick dip-bounce day trades lose (2025-26 -$63 / -$36 a month) -> FAILED |
| Round 59 (`results/ROUND59_PLAN.md`, 2026-12-01) | Crypto catch-up trade (one coin's second-leg signal buys the other coin if it has not broken out), 30-minute / 2-hour: **0 of 4 pass** (best 2017-22 t 1.32; laggards do not reliably catch up) -> FAILED |
| Round 60 (`results/ROUND60_PLAN.md`, 2026-12-01) | Storm-score filters (keep top-30% predicted-move hours / drop bottom 30%) on the 30-minute and 2-hour crypto second leg: **0 of 4 pass.** 30-minute STORM-ONLY is a near miss: kept trades +0.21R vs +0.00R (2023-24) and +0.31R vs -0.04R (2025-26), drop -$871 -> -$649, but beats random filters only 87% / 84% -> watch |
| Round 61 (`results/ROUND61_PLAN.md`, 2026-12-01) | Managing the 30-minute crypto second leg (exit on the 2h / 4h trend instead of the 30m one, break-even stop at +1R): **0 of 3 pass** (one position per coin). Holding on the 2h trend: $221 / $89 / $60 a month vs $108 / $53 / $61 with bigger drops (2025-26 -$1,075 vs -$871); break-even ~ no change. (The first run let slow-exit trades overlap = doubling up; corrected.) Keep the plain exit |
| Round 62 (`results/ROUND62_PLAN.md`, 2026-12-01) | Practical profile of the 30-minute crypto second leg ($33 a trade): 2-3 trades a week, win 33-51%, months up ~60%, worst month -$265, longest losing streak 17 trades; **lumpy** - 2017 +$3,258, 2019 +$2,353, 2020 +$2,041, 2026 +$1,152 but 2018 / 2021 / 2022 / 2024 / 2025 near flat ($-93 to $+289 a year). Worst 2017-26 drop -$871 -> ~$16 a trade keeps it within 25% of $1,650. With the 4h Keltner rule: $200 / $130 / $74 a month, drop up to -$1,316 |
| Round 63 (`results/ROUND63_PLAN.md`, 2026-12-01) | Cost / liquidity filters on the 30-minute crypto second leg (skip wide-spread entries; US hours only): **0 of 2 pass**, both near misses: since 2023 kept trades +0.30-0.40R vs removed ~0R and worst drop about halved (-$871 -> -$511 / -$518), but 2025-26 beats random only 82% / 86%; no effect in 2017-22 -> watch |
| Round 64 (`results/ROUND64_PLAN.md`, 2026-12-01) | One crypto second-leg bot spread over 30m / 1h / 2h / 4h at a quarter risk each: **fail** - $82 / $55 / $36 a month with drops -$141 / -$293 / -$469; smoother in 2017-22 but not better than the best single version at equal drop in 2023-24 (4h) or by Sharpe in 2025-26 (30m) |
| Round 65 (`results/ROUND65_PLAN.md`, 2026-12-01) | 200-day bull / bear switch for the crypto second leg (longs only in bull phases; shorts only in bear phases): **0 of 4 pass.** In 2025-26 the 30-minute longs taken in bear phases made +0.34R and those in bull phases -0.01R - a bull-only switch would have removed the profit; bear-only shorts 2025-26 -$22 / +$9 a month -> FAILED |
| Round 66 (`results/ROUND66_PLAN.md`, 2026-12-01) | **Small stop, big target on the crypto second leg** (0.75-ATR stop, 5R target or run, 30m / 2h): **0 of 4 pass.** Win rate falls to 13-22%; similar money to the 3-ATR stop but drops up to -$2,821 at $33 a trade (30m RUN $108 / $73 / $93 a month, t 1.56 / 0.65); 5R targets lose. Even with the direction known, tight stops get shaken out -> FAILED |
| Round 67 (`results/ROUND67_PLAN.md`, 2026-12-01) | Gold at round-number levels ($25 / $50): fade the first touch, or follow an hourly close through it: **0 of 4 pass.** Fading loses every year (REJECT-50 -$32 / -$40 / -$53 a month, t -5.16, worse than random 100% of draws) - gold pushes through round numbers; following the break only breaks even ($3 / $3 / $11) -> FAILED |
| Round 68 (`results/ROUND68_PLAN.md`, 2026-12-01) | **Night scalper** (fade 15-minute Bollinger 2.0 / 2.5 extremes 18:15-23:00 New York, target the middle band, 2-ATR stop), 7 FX majors: **0 of 2 pass** - every pair loses every year (-0.19 to -0.25R a trade, t -14); XM's evening spread eats the small pull-backs -> FAILED |
| Round 69 (`results/ROUND69_PLAN.md`, 2026-12-03) | **User's chart: gold EMA 8/13/21 'fan' staircase** - enter when the fan opens after a flat patch, ride until a close below EMA21 (1 / 5 / 15-minute, and join-at-+2-ATR on 1-minute), London-NY hours: **0 of 4 pass, negative even with zero costs.** Only ~1 in 8-9 fan-openings becomes a big run (+2.4R each); the rest fizzle (-0.5R). 1-minute: 9 trades a day, win 22%, -0.18 to -0.25R a trade ($-1,117 a month at $33 in 2025-26); typical run after entry only 2-3 spreads -> FAILED |
| Round 70 (`results/ROUND70_PLAN.md`, 2026-12-03) | Gold staircase 'step': buy the resumption after a pause to EMA13 inside an open fan (1 / 5 / 15-minute): **0 of 3 pass**, negative before costs in every period (5-minute 2025-26 $-155 a month) -> FAILED |
| Round 71 (`results/ROUND71_PLAN.md`, 2026-12-03) | **Tailoring the user's gold EMA-fan**: 144 versions (5 / 15 / 30 / 60-minute, fan or power-candle trigger, none / 4-hour fan / daily trend filter, EMA8 / EMA21 / 2R exits, both or long), chosen on 2017-22 only: **0 qualify** (45 of 144 positive; best 60-minute power candle $8 a month, t 1.84); unseen years 30 / 71 of 144 positive -> FAILED |
| Round 72 (`results/ROUND72_PLAN.md`, 2026-12-03) | Gold fan with a power candle on 1h / 2h / 4h bars (72 versions, chosen on 2017-22 only): **0 qualify** (best 60-minute $7 a month, t 1.66; 2h / 4h worse); unseen years 26 / 24 of 72 positive -> FAILED. The gold fan cannot be tailored past XM's costs |
| Round 73 (`results/ROUND73_PLAN.md`, 2026-12-03) | The user's EMA-fan staircase on BTC / ETH (48 versions, 15m-2h, chosen on 2017-22 only): 3 finalists (2-hour fan, $40-96 a month in 2017-22, t 3.1-3.5, beat random 100%) **all fail on unseen years** (2023-24 $-26 to $+23, 2025-26 $-21 to $-44 a month); 8 / 11 of 48 positive in 2023-24 / 2025-26 -> FAILED. Entering when the move starts died after 2022; joining once it is +2 ATR (second leg) still works |
| Round 74 (`results/ROUND74_PLAN.md`, 2026-12-03) | **User's request: catch the next wave after a pullback** (swing-based: wave >= 3 / 5 ATR, pullback 23.6-50% or 38.2-78.6%, enter when a close breaks the last 3 bars' highs, stop under the pullback low, measured-move / 2R / EMA21-ride exits; 15m-2h; gold and BTC / ETH; 192 versions chosen on 2017-22): **0 pass.** Gold: 0 qualify (23 of 96 positive). Crypto: 2 qualify (2-hour, shallow, EMA21 ride, long: $99 / $10 / $25 a month), still positive on unseen years but too weak (t 0.30) -> FAILED, crypto = watch |
| Round 75 (`results/ROUND75_PLAN.md`, 2026-12-03) | Next wave after a pullback on 3h / 4h / 6h crypto bars (48 versions chosen on 2017-22): 46 of 48 positive in 2017-22; **1 finalist passes the gates** (3-hour, wave >= 5 ATR, 23.6-50% pullback, 3-bar turn, ride to EMA21, long): $113 / $48 / **$4** a month; the other 2 finalists $102-119 / $13-45 / $53-57 but fail 2023-24 t. All finalists positive on unseen years |
| Round 76 (`results/ROUND76_PLAN.md`, 2026-12-03) | Nearby settings for that pass: **not robust** (7 of 11, needed 8) - 2017-24 solid in every neighbour, 2025-26 around zero (-$21 to +$20 a month) -> not a bot candidate; watch. The 30-minute second leg stays the better wave-catcher |
| Round 77 (`results/ROUND77_PLAN.md`, 2026-12-03) | **User's request: MAX TEST on gold - buy the pullback to catch the big move** (46,080 versions: 1-min to 4-hour bars x wave 2-6 ATR x 5 pullback zones x 4 turn rules x long / short x EMA-ribbon / 4h-fan / no filter x London-NY / all hours x 6 exits incl. the staircase trail; chosen on 2017-22; before-costs run too): **0 pass.** 1-minute bars: 21 of 5,760 positive in 2017-22 (1,886 before costs - a coin flip; the spread eats the waves). 1 qualifier (30-min, ribbon, London-NY, long, measured move): $33 / $5 / $24 a month, fails 2023-24 t. No version catches 90% of big moves; the best catchers (50-85%) make ~$0-37 a month, the profitable ones catch 15-45%. Walk-forward re-picking each year: $22 a month 2020-26, t 1.71 -> tailoring does not work |
| Round 78 (`results/ROUND78_PLAN.md`, 2026-12-03) | Gold ribbon-pullback long family (15 / 30-min, EMA ribbon or 4h fan, London-NY, 1,920 versions) judged as a whole: the filter helps and beats random timing (median 93%), but the family made $8 / **-$1** / $7 a month (38% of versions positive in 2023-24) -> **not a real family**; watch |
| Round 79 (`results/ROUND79_PLAN.md`, 2026-12-03) | **Why gold's big moves don't pay** - deep dive on the ribbon-pullback rule (1 / 5 / 30-min): trades INSIDE big moves make +$1,008 / +$988 / +$1,038 a month on 1-min, but the false starts (3 of every 4 trades, win 11-14%) cost -$1,765 / -$1,425 / -$1,641 -> -$757 / -$437 / -$604 (before costs about break-even); 52-65% of each big move is gone before the rule can enter, 19-41% given back after; no entry-time measure tells big moves from fizzles out of sample except a weak 30-min model clue (+$23 / +$64) -> round 80 |
| Round 80 (`results/ROUND80_PLAN.md`, 2026-12-03) | Round 79's two gold clues: (A) 30-min pullback entries picked by a model trained on 2017-22 (12 entry-time measures; picks pullbacks with the bigger trend, expanding range and volume; ride with the staircase stop) - $24 / $64 a month 2023-24 / 2025-26 at $33 risk, beats random 96%, holds 1.5x spread, 10/10 neighbours (3 duplicates), walk-forward $73 -> **PASS with caveats** (those years were already seen in round 79; best 3 trades = 67% of the profit; 16-hour holds; a plain 4-hour-trend filter made more recently) = demo candidate; (B) ribbon pullback with a wider stop and 2R target $23 / $12 / $34 -> FAILED (2023-24 t 0.71, 5/11 neighbours) |
| Round 81 (`results/ROUND81_PLAN.md`, 2026-12-03) | **User's goal $30 a day: scoreboard of everything that passed** on $1,650 at $33 a trade - income system 7 bots $9.0 / $9.9 / $7.5 a trading day; + crypto 30-min second leg $14.0 / $12.3 / $10.3; + gold 30-min model **$19.6 / $13.9 / $13.4 a day** ($425 / $302 / $289 a month, 2.4 trades a day, worst 2025-26 drop -$1,077 = 65% of the account). Gap to $30 a day: ~$3,600 account at 2%, or ~6 more unrelated streams like the crypto 30-min leg |
| Round 82 (`results/ROUND82_PLAN.md`, 2026-12-03) | More day-trading streams for $30 a day: crypto second leg on 15-min ($70 / $21 / **-$64** a month), crypto second leg SHORT 30-min / 1-hour, gold second leg 30-min (only the 2025-26 rally), crypto pullback model 30-min (memorised 2017-22, 2023-24 t 0.10): **0 of 5 pass** -> FAILED |
| Round 83 (`results/ROUND83_PLAN.md`, 2026-12-03) | **User: $1,000 at up to 10% a trade, 'good and lose small'** - my risk engine (risk 2.5-10%, open cap, day stop, shrink after a drop, hot-hand pause; 96 settings) on all passed streams: **0 of 96 keep the worst month >= -$200 and drop >= -$300**. Plain 10% = $30.52 a day in 2017-22 but drop -$2,759 (wiped out); $25 a trade = ~$10 a day (2023-26 $10.14) with drop -$790; $50 = ~$18-21 a day, drop -$1,649 -> FAILED |
| Round 84 (`results/ROUND84_PLAN.md`, 2026-12-03) | **Fix the losing stretches** (user: 'then do something about it'): the 5 worst stretches last 1-3 months, led by the US index breakouts and crypto legs; streams are NOT correlated (+0.07) - small edges add up bad luck. Fixes chosen on 2017-22: trend gate per stream, dead weight out, both: **0 of 3 cut the days of profit lost** (2025-26 87 / 116 / 137 vs 80). $1,000 with a $300 worst drop = ~$10 a trade = ~$4 a day -> FAILED |
| Round 85 (`results/ROUND85_PLAN.md`, 2026-12-03) | Size by market-wide trendiness at entry (6 markets' 20-day efficiency): no pattern per trade at entry (round 84's 'trending days earn more' was hindsight); best 2017-22 variant worse in 2025-26 (134 days lost vs 80) -> FAILED |
| Round 86 (`results/ROUND86_PLAN.md`, 2026-12-03) | **One learning model on the pooled trades of all 10 passed streams** (6,286 trades, 23 inputs known at entry: stream, hour, own market's volatility / trendiness / location, all-market state, recent results; trained 2017-22 only, cross-fitted): its ranking is a coin flip on unseen years (rank corr +0.006 / -0.010). Chosen HALF size for the bottom 50%: days lost 39 / 68 vs 40 / 80, $11.2 / $11.8 a day, but random halving of the same trades does as well (beats random 80% / 93%) -> **FAILED** |
| Round 87 (`results/ROUND87_PLAN.md`, 2026-12-03) | **Risk budgeting: each stream its own size** (edge / variance, mean-variance, equal swing, t-stat thirds; chosen on 2017-22): W1 edge / variance cuts 2017-22 days lost 69 -> 50 but 2023-24 49 vs 40 and 2025-26 108 vs 80 (the gold model, weakest in 2017-22, is the best stream in 2025-26); beats random splits 64% / 29% -> **FAILED; equal $33 sizes stay best** |
| Round 88 (`results/ROUND88_PLAN.md`, 2026-12-03) | **Yen trend as an 11th stream** (USDJPY 1-hour Keltner 50 / 2.5 ATR longs, the deep-history survivor): alone +0.250 / +0.079 / +0.027R a trade ($41 / $16 / $5 a month at $33), double spread +0.110R, beats random long entries 95%, monthly correlation with the other streams -0.19 to +0.11 - but added to the system days lost 84 / 47 / 92 vs 69 / 40 / 80 (its losing runs land in the bad stretches) -> **FAILED** (watch; the 50 / 1.5 version holds better) |
| Round 89 (`results/ROUND89_PLAN.md`, 2026-12-03) | **Shelved crypto legs as extra streams** (second leg 2h / 1h / 4h, third leg 2h; BTC + ETH): chosen all four: $26.7 / $23.9 / $18.4 a day at $33 a trade but days lost 50 / 50 / 86 vs 69 / 40 / 80 -> **FAILED**. Post-hoc watch: the 2h third leg alone would have lowered days lost in every period (63 / 37 / 78) |
| Round 90 (`results/ROUND90_PLAN.md`, 2026-12-04) | **Gold playbook bot** (user: "tailor something / set rules like how you trade and create a bot"): GOLD 30-min pullback (push 3 ATR, 23.6-50%, 2-bar turn) only with the 4-hour EMA 8/13/21 trend, stop 0.25 ATR past the pullback, staircase stop, 5-day cap. $33 a trade: $2.34 / $1.79 / $6.42 a trading day (2017-22 / 2023-24 / 2025-26); beats random 100% both eras; 1.5 x spread ok; 7 of 8 nearby ok; 7 of 10 years up; the bot (`bot/strategies/gold_playbook.py`, `config_gold_playbook.yaml`) copies the test (100% of trades, +3% R) -> **PASSES (backtest)**, but win 23-31%, 21 losses in a row, $20 a trade ($1,000 at 2%) = ~$1-4 a day, worst drop -$945 (2017-22); at each year's recorded spread 2017-22 falls to +0.064R. Built, not started |
| Round 91 (`results/ROUND91_PLAN.md`, 2026-12-04) | **GFT (Goat Funded Trader) prop challenges** (user: "check the gft prop firm / $250 / consistency rule / make sure their rule passes our strategy"): 6 challenges <= $250 replayed on our bots' trades (starts every 14 days 2017-26, GFT commission added, account guard). Income system (7 bots): pass 92-100%, funded ~$1,100-1,470 a month at 0.3-0.45% a trade with the guard; with today's bots unchanged (0.125% a bot) GOAT 2-step $391-480 a month; stops slipping 0.15R: ~$370-540. Gold bot alone: pass 38% (2017-22), stuck at the floor. Promo 40% consistency holds up 2-3 payouts a year (gold bot: almost all); Instant 15% pays ~0. 1%-floating account breaks on slippage -> **PASSES (backtest)**: income system on **2 Step GOAT $100K ($248)**, ~$20-50 a trading day funded, ~5 months to pass. Not modelled: floating dips, GFT spreads, selection bias |
| Round 92 (`results/ROUND92_PLAN.md`, 2026-12-04) | **Scalping: which RRR is better?** (user: "1:1 with a good win rate or 1:1.5 or more / whats rrr is better"): gold, 7 FX, BTC, ETH on 1 / 5 / 15-minute bars, 4 entries (trend pullback, breakout, BB+RSI fade, session-open break) + random, stop 1 ATR, targets 1:0.5 / 1 / 1.5 / 2 / 3: 780 tries, 0 positive in 2017-22 after costs. RRR barely matters (gold 5m: 1:1 win 39% need 50%, 1:3 win 21% need 26%, all ~-0.21R = -$7 a trade); no costs every RRR ~0 like random. Cost share of the stop decides: gold 1m 54% / 5m 21% / 15m 11%, FX 1m 215% / 5m 81% / 15m 43% -> **FAILED** |
| Round 93 (`results/ROUND93_PLAN.md`, 2026-12-04) | **AMD - accumulation, manipulation, distribution (ICT Power of 3)** (user: "how about the strategy of accumulation manipulation distribution"): Asian range (19:00-23:59 NY) swept in London then a 5-minute close back inside (plain / tight Asia / with trend), and midnight-open Power of 3 (limit 0.2 ATR beyond the open with trend; fake + reclaim with / without trend); exits other side or yesterday's high/low, 2R, 12:00, 16:00; gold, 7 FX, BTC, ETH 2017-26: 288 tries, 0 pass BUILD. After a London sweep price went 1 more Asian range the sweep's way first on 46% of days vs back to the other side 39% (fake-outs are rarer than real breaks). Sweep -$8.5 a trade (-$66 a day on 10 markets), Power of 3 -$3; no costs ~0 -> **FAILED** |
| Round 94 (`results/ROUND94_PLAN.md`, 2026-12-05) | **Gold AMD deep dive, every confluence** (user: "dive deeper / find a gem out of nothing / add all confluences / tailor it to gold"): London (Asia range) and New York (midnight-08:00 range) sweeps, entries reclaim / market-structure shift / FVG limit, 5 exits, 9 ICT confluences (trend, discount, took yesterday's high/low, SMT vs a DXY stand-in, tight range, displacement, fast rejection, Tue-Thu, shallow sweep) + news days. Score test 0 of 150 pass; more confluence does NOT help (NY: score 4 +0.12R, score 8 -0.28R); discount and shallow sweeps hurt. Search of 46,860 mixes: best t 2.8 under the 2.98-3.33 noise ceiling; the 2 best leads lose unchanged on FX + crypto (-$3 / -$4 a trade). Best plain setup NY FVG ~break-even -> **FAILED** |
| Round 95 (`results/ROUND95_PLAN.md`, 2026-12-06) | **User's chart: sell the pullback retest of the EMA 8/13/21 ribbon (GOLD 1-minute, EMA 200 trend)**, fixed rule, 1R / 2R / ride exits: replay on the user's own 2 weeks - the screenshot window had 1 signal (+$66), all of 4 Dec +$264 (11 won / 14 lost), the 2 weeks -$664 (290 trades, 29 a day); 2017-26 at today's costs: **0 of 9 pass**, -0.17R to -0.43R in every period (2R 2025-26: -$6.18 a trade, -$160 a day); no costs = 0 (a coin flip), spread = 14-26% of the 1-minute stop -> FAILED |
| Round 96 (`results/ROUND96_PLAN.md`, 2026-12-06) | **Bitcoin's US clock since the spot ETFs** (own pick: the "10 am dump" / weak US hours claim, ETF era 2024-26, 2017-23 control): sell 09:30-10:30 / 10:00-11:00 / 09:30-12:00 / 09:30-16:00, buy 16:00-09:30: **0 of 5 pass** (BTC -$0.96 to $0.00 a trade, no costs ~0, years flip; ETH all lose -$0.64 to -$2.29). Only new clock pattern: a small bounce after 16:00 NY on BTC and ETH (+0.04-0.06%, t ~3), smaller than one spread -> FAILED (watch) |
| Round 97 (`results/ROUND97_PLAN.md`, 2026-12-06) | **Social-media strategies** (web survey of TikTok / Facebook / Instagram / Reddit / X write-ups: ~80% repackaged ICT): Stacey Burke **First Red / Green Day** (3-day setup, London / NY window, 5-min EMA20 trigger, 2.5R / 3-hour / the post's 20-pip stop 50-pip target) and the **ADR exhaustion fade** (1 / 1.5 x ADR, target 50% ADR or 2R), gold / FX / crypto: **0 of 26 pass**. Day 3 closes the expected way only 28% of the time; FX -$2 to -$9 a trade; ADR fade FX -$8 a trade (-$80 to -$97 a week), loses even with no costs -> FAILED |
| Round 98 (`results/ROUND98_PLAN.md`, 2026-12-06) | **Copy-trading study + central-bank decision drift**. Survey of long-running real-money copy-trade records (MQL5 Signals, Darwinex): 7 of the 15 most-copied MQL5 signals are grid / averaging (62% of the copied money); long-lived non-grid ones are gold breakout / trend traders (tested families), earning ~1-6% a month. New idea from Darwinex THA (Thales): trade the first 15-minute move after ECB / BoE / BoC / RBA / RBNZ / SNB decisions, 4-hour hold: **0 of 18 pass**; the move continues only 51% of the time; all decisions -$4 a trade; big first moves (>= 0.3 ATR) +$1 to +$3 a trade but t < 1 (17 a year) -> FAILED (watch) |
| Round 99 (`results/ROUND99_PLAN.md`, 2026-12-08) | **User's request: EMA crossover strategies** (9/21, 12/26, 20/50, 50/200 x 1h / 4h / daily x plain cross-back exit / EMA200 trend filter / ADX>=25 / 1.5-ATR stop + 2R target x both sides or long only; 288 tries, minute-path stops, today's costs): **FX 0 of 96** (every FX pair loses, 1h 9/21 -$2 a trade, -$77 a week on 7 pairs); **GOLD 0 of 96** (near $0 in 2017-22, gains only in the 2023-26 rally, long side); **CRYPTO 15 of 96 pass the gate, 7 also beat random entries** (best: 4h 12/26 + EMA200 long $28 / $10 / $12 a trade, ~$9-13 a week on BTC + ETH; 1h 50/200 ADX both $37 / $10 / $14 a trade, $14-35 a week) but CHECK / EXAM t only 0.2-1.4 -> follow-up (`results/round99/overlap.txt`): **none of the 7 adds money to the crypto Keltner bots** at equal drop in all 3 periods; the trades they take outside Keltner trades lose $12-34 each in every period (their profit IS the Keltner moves), monthly corr up to +0.97 -> FAILED everywhere |
| Round 100 (`results/ROUND100_PLAN.md`, 2026-12-08) | **User's own rule set**: trend by swing support / resistance + 1-2-3 move after a break, pullback of more than 3 candles, entries close above / below the previous body (+ retest version), wick-to-wick engulfing, double bottom / top (> 5 bars apart, no body beyond the first bottom, entry after the retest; + full-retest version); stop beyond the pullback, 1R / 2R / 3R / ride-the-trend exits; 15m / 1h / 4h; gold / FX / crypto (180 tries, signals checked candle by candle): **0 of 180 pass.** Every entry type -$5 to -$7 a trade (win 28-29%), every market negative; mostly <= 0 even without spread. Closest: crypto 1h close-above + ride $9.77 / $2.36 / $1.50 a trade (t 1.9 / 0.4 / 0.2) -> FAILED |
| Round 101 (`results/ROUND101_PLAN.md`, 2026-12-08) | **User's request: plain market structure (higher high + higher low / lower high + lower low) with different confluences**: break-of-structure and buy-the-higher-low entries, 7 confluence settings (none, EMA200, higher-timeframe structure, RSI 50, ADX 25, London+NY hours, EMA200+HTF+RSI), 1R / 2R / 3R / ride, 15m / 1h / 4h (504 tries): FX 0 positive in all periods (-$4 to -$9 a trade); gold 0 pass (-$1.23 / -$2.57 / +$1.69); no confluence turns a loss into a profit. Crypto: 4 pass gate + random, but **none adds money to the Keltner bots** in all 3 periods; closest 4h BOS + EMA200 ride ($6.9 / $10.7 / $7.1 a week alone; fails only 2017-22 at equal drop) -> FAILED, crypto 4h BOS + EMA200 = watch |
| Round 102 (`results/ROUND102_PLAN.md`, 2026-12-09) | **User's request: HH / LL structure + Fibonacci retracement + support / resistance + candlestick confluences**: 38.2-50 / 50-61.8 / 61.8-78.6% zones of the last structure leg, triggers none / engulfing / hammer / close beyond the previous candle, confluences S/R (old swing level), EMA200, higher-timeframe structure, London+NY, all three; exits leg high / 2R / 127.2% / ride; 15m / 1h / 4h (2,592 tries, 5.8M trades): **0 pass** (2 gate passes, both fail random). Deeper zones lose more (FX -$4.79 -> -$6.07 a trade); candles change < $1; S/R adds nothing; leg-high target wins 57-61% yet loses; every market negative (gold closest, -$0.53 to -$1.49) -> FAILED |
| Round 103 (`results/ROUND103_PLAN.md`, 2026-12-09) | **User: 'maybe we missed a confluence'**: all 437,115 trades of rounds 99-102 (2R exit) tagged with 20 confluences (EMA200 / EMA50 / slope / distance, RSI, ADX, volatility, session, weekday, daily / weekly / higher-timeframe trend, yesterday's candle and high / low, Bollinger %B, candle body, stop size, last 5 closes, spread / stop, momentum); every single + pair searched vs a shuffled luck baseline: **strict 0 survivors (luck 0.1)**; loose (positive all periods) FX 0, crypto 0, gold 10 vs luck 1.9 (all 'momentum with you' + Thu / Fri, t ~1) -> no missing confluence; the base entries have no edge |
| Round 104 (`results/ROUND104_PLAN.md`, 2026-12-10) | **User's video (day trader short Apple puts): EMA rejection candle (long wick through the EMA, closes back, lower high) + stop at the lower high + trailing stop**; every EMA (5-200), 5m / 15m / 1h, exits her swing trail / close back over EMA / 3-ATR trail / fixed 2R / break-even + trail, confluences psychological level, EMA200, London+NY (2,700 tries, 1.4M signals): **0 pass**. Trailing does not help (FX -$8.15 vs -$8.48 fixed), every EMA loses (-$2.7 to -$9.8 a trade), win 15-21%; tight stop (~0.9 ATR) so spread is heavy, but even with no spread ~0 -> FAILED |
| Round 105 (`results/ROUND105_PLAN.md`, 2026-12-10) | **User: 'find a winner strat' - trend-indicator zoo**: 12 untested families (Aroon, Vortex, linear regression, KAMA, Supertrend, Hull, Ichimoku, PSAR, Heikin-Ashi, TRIX, TSMOM, CCI) x 2 settings x 1h / 4h / D x long / short x own exit / + chandelier (864 tries, 1.86M trades): FX 0 (all lose $2-4 a trade); gold longs positive but 0 pass (2017-22 t <= 1.81, the 2023-26 rally); **crypto 28 pass gate + random (4h longs, every family) but 0 add money to the Keltner bots** (together $3.9-11.9 vs $14.0 a week in 2017-22) -> the crypto trend edge is real but already owned; no new stream |
| Round 106 (`results/ROUND106_PLAN.md`, 2026-12-11) | **User: 'news ... fundamentals + technicals'**: economic-surprise momentum (22,884 ForexFactory actual-vs-forecast surprises 2007-2025, per-currency score over 30 / 60 / 90 days, pair = base - quote, gold = -USD), weekly hold, strong-weeks filter, EMA50 / 20-day chart confluence (36 versions + 2 chart-only controls, FX majors + gold): **0 pass** - FX -$0.70 to -$1.58 a trade in 2017-22 (beats chart-only but still a loss), gold ~0 then negative in 2023-24 -> FAILED; surprises are priced in fast, no weekly drift |
| Round 107 (`results/ROUND107_PLAN.md`, 2026-12-11) | **User: 'do it before the upcoming news'** - guess the surprise the evening before (last surprise repeats, 7-day data flow, forecast vs previous, vote; price lean follow / fade), 9,759 high-impact releases 2007-2026, in at 17:00 NY the evening before, out at release-day close, FX majors + gold: **0 of 12 pass**. Surprise sign guessed 48-53% (coin), 2025-26 41-49%; FX -$1.1 to -$3.1 a trade every period, gold ~0 -> FAILED; the consensus forecast already prices in all public info |
| Round 108 (`results/ROUND108_PLAN.md`, 2026-12-20) | **User: 'my peer turned 500 into 900 selling gold at night, closing next day' + exit when invalidated + more patterns**: GOLD sells at all 23 hours (next-day / invalidation / either exit, downtrend filters) and 9 chart patterns (double / triple top, head and shoulders, rectangle, triangles, wedge, flag, failed breakout; 15m / 1h / 4h, both sides), 492 tries: **0 pass**, none with 2017-22 t >= 2. The peer's months were gold's ~$800 fall: 0.01 lot every night, no stop = +$583-830 in Sep-Nov 2026 but -$2,700 to -$3,400 from 2017 to Aug 2026. Invalidation exit slightly better than a fixed time, no edge by itself. Watch: inverse head and shoulders buys (t 0.9) -> FAILED |
| Round 109 (`results/ROUND109_PLAN.md`, 2026-12-20) | **User: 'buy when rising, sell when falling' + pattern recognition**: round 108's 9 chart patterns unchanged on BTC / ETH and 7 FX majors, with / without the daily trend, invalidation exits (432 tries): trading with the trend improves buys but sells in falling markets and all FX still lose; inverse head and shoulders does not carry over from gold. **1 gate + random pass: crypto 1h bull flag buy in an uptrend** (+$4.70 / +$1.43 / +$6.85 a trade at $10 risk, ~24 a year) but it does not add to Keltner in all 3 periods, ETH loses in 2023-24, 70% of profit from 5 trades -> WATCH, no new bot |
| Round 110 (`results/ROUND110_PLAN.md`, 2026-12-20) | **User: 'a bot that is a risk taker'**: proven rules at 2-30% risk a trade, compounding, real lots, 2,000 simulated years per pool. **5% a trade on crypto trend + add to winners + gold chosen** for $500 and $1,650; as built, $1,650, 2023-26 pool: middle year $4,207, double 59%, down 17%, bust 0%, middle worst drop 45%; 10% = bust 14%, 20% = bust 62%. Straight replay 2025-26: $1,650 -> $3,740 with a 70% drop. Built `run_risk_taker.bat` + 5 `config_risk_*.yaml` + `lt_kelt_add` -> READY FOR DEMO, not started |
| Round 111 (`results/ROUND111_PLAN.md`, 2026-12-20) | **User: 'take riskier trades'**: chasing strength with tight stops, re-entry after a stop-out and stacked units, 144 tries (crypto + gold, 30m / 1h / 4h): **17 pass the gate, 14 also beat random starts, all buys.** Crypto 4h re-entry (momentum push / 20-day breakout / spike chase): +1.83 / +1.70 / +0.80R, +2.26 / +1.96 / +1.10R, +1.51 / +1.50 / +0.25R a campaign, positive in all 9 variations. Gold 30m spike dropped (fails with 0.02% worse fills). Built: `lt_bold`, six `config_bold_*.yaml` at 2%, `run_bold.bat` -> READY FOR DEMO, not started; as built, round 110 at 5% still makes more ($4,326 vs $2,890 middle year in the worse pool) |
| Round 112 (`results/ROUND112_PLAN.md`, 2026-12-20) | **User: 'find more strategy' + 'a bot that is analyzing the market from time to time'**: analyst bot (10 trend votes re-checked every 1h / 4h / day / week), best-of-10-markets picker, and 7 new ideas (smooth trends, 5-minute up / down variance, 10/20-day dips, streaks, quiet trends, session memory, crypto weekends), 269 tries: FX 0 and gold 0 pass; **5 pass gate + random, all crypto 4h buys, 0 add money to the Keltner bots** (corr +0.89). Analyst (10 of 10 votes, BTC + ETH): +0.63 / +0.67 / +0.19R, 39 of 39 nearby settings positive; at 2% about level with Keltner in 2023-26 ($1,996 vs $2,011 middle year). Built as a replacement: `lt_analyst`, `config_analyst_*.yaml`, `run_analyst.bat`; plus the read-only report `tools/market_analyst.py`, `run_market_report.bat` (updates every 10 seconds). Faster decisions (hourly, every minute) do not beat 4-hourly in all periods; votes on 1-minute candles lose ~$29 a $33 trade -> READY FOR DEMO, not started |
| Round 113 (`results/ROUND113_PLAN.md`, 2026-12-20) | **User: 'analyze the market itself so it can trade exactly the status ... it should adapt'**: the market's condition (trend up / mixed / down x quiet / normal / busy, with or without the daily trend) picks the trade type (ride, breakout, fade, both sides), re-learned every month from the past only, plus a fixed textbook version; 1h / 4h, 54 tries: **0 pass**. Closest crypto 4h $7.81 / $6.51 / $1.35 a trade but beats shuffled conditions only 78% in 2023-26 and makes $2.8 / $7.1 / $2.0 a week vs Keltner's $11.1 / $17.8 / $4.4. Only buying rising crypto (and gold in its rally) pays, so there is little to switch to -> FAILED, not built |
| Round 114 (`results/ROUND114_PLAN.md`, 2026-12-21) | **User: 'lets go with 20 dollars per day'** - sizing, no new strategy. All ten proven bots together need the least risk: at 3.5% of $1,650 ($57.75 a trade) they average $16.70 / $22.22 / $21.44 a trading day as built. Worst 2023-26 drop $1,695 at a fixed size; chance of losing half in a year 20-23% on $1,650, 4-7% on $3,000, 0-1% on $5,000; 0.05R worse fills -> $16.65 a day -> BUILT for demo (`run_20_a_day.bat`, `config_day20_*.yaml`), not started |
| Round 115 (`results/ROUND115_PLAN.md`, 2026-12-21) | **User: 'is there a way tho? what about the fvg?'** Fair value gaps on 1h / 4h / daily, limit order at the gap edge or middle, optional market-analysis filter (10 votes or 200 EMA), stop beyond the first candle or 3 ATR, 2R or trend exit; 432 tries on FX / gold / crypto: **0 pass** (4 crypto 4h pass the first gate but lose to random entries in 2023-26). A first run showed gold winning 10 of 10 years, but that came from a fill-order bug (older gaps filled later blocked newer losers), found and fixed before building -> FAILED, not built |
| Round 116 (`results/ROUND116_PLAN.md`, 2026-12-21) | **User: 'ema crossover all emas, buy or sell when the candle hits that ema, add every confluence'**: all 78 EMA pairs (5-200) crossing on 1h / 4h / daily, plus touch-the-EMA entries in the trend with a 9-point confluence score (analysis votes, EMA200, daily trend, RSI, ADX, strong candle, support / resistance, higher low, session), 2,512 tries: FX 0 positive (more confluence does not help), gold 0 pass, crypto 83 gate -> 4 beat random -> **0 add money** to Keltner. Closest: crypto 4h EMA 10/100 cross, $12.2 / $10.0 / $17.4 a week alone, together with Keltner misses only 2023-24 -> FAILED, watch |
| Round 117 (`results/ROUND117_PLAN.md`, 2026-12-22) | **User: 'do whatever you can so we can replace my day job'**: all big families already tested, so the funded-account route was re-sized with GFT's Dec 2026 rules (best-vs-worst trade rule, 3% payout fee, $400K per trader): **the ten bots on a 2 Step GOAT $100K, exam 0.25% / funded 0.1% a trade: pass 100% / 100%, 7-8 months, $633 / $446 a month paid; stress (losers 0.15R worse) 73-93% pass, $267-283 a month.** Four accounts ~$1,800-2,500 a month in the backtest (~$1,100 stressed) -> PASSES (backtest), GFT bots not built |
| Round 118 (`results/ROUND118_PLAN.md`, 2026-12-22) | **User's ICT / SMC chart (NZDUSD 4h: order block + inducement + BOS, liquidity sweep)** on 1h / 4h / daily, limit or confirmation entry, drawn target or 3R: **0 of 501 pass**; FX 4h blocks $-7.03 / -4.30 / -8.61 a trade, win 20%, about the same as random entries; inducement does not help. The OPPOSITE trade: 3 of 503 pass and beat random but fail the neighbour check; WATCH: crypto daily N2 middle 3R faded, $+3.17 / +3.70 / +4.01 a trade, 85% wins, ~30 trades a year, only $6-13 a month at $33 a trade -> FAILED, nothing built |
| Relative strength (`results/RELATIVE_STRENGTH_PLAN.md`, 2026-11-28) | Currency strength (8 currencies via the 7 majors) and cross-market ranking (7 FX + gold + BTC + US500 + US100), follow or fade, 15m / 1h / 4h / D1, 384 setups: 0 pass 2017-22, best +0.019R (t 0.2) -> FAILED |
| Tailored from scratch (`results/TAILOR_PLAN.md`, 2026-11-28) | Rule miner, ~46k rules per market, best 5 kept per market on 2017-24: past ~$239/month (80% months up) -> unseen 2025-26 ~$46/month (t 0.6). Only US500's 5 rules held (Monday / late-morning 4-hour longs: unseen +0.25R, t 2.3; also positive on US100 / US30 / GER40) -> WATCH, forward demo needed |
| Gold from GitHub / MQL5 / papers (`results/GOLD_WEB_PLAN.md`, 2026-11-28) | 8 gold candidates, 5m-1h (Kalman regime, squeeze breakout, 1h trend follow, cost-gated fade, flight-to-gold, COMEX-settle momentum, London first-hour fade, evening long): 0 pass; best evening long +0.018R t 1.1 -> FAILED |
| Gold Trend Rider, my own design (`results/GOLD_TREND_RIDER_PLAN.md`, 2026-11-28) | 1h dip-buy inside an uptrend (EMA400 + 20-day momentum), trailing stop, multi-day hold, 24 settings: best 2017-22 +0.077R (t 0.4); no better than random entries in the same uptrend -> FAILED |
| Gold breakout ladder (`results/GOLD_LADDER_PLAN.md`, 2026-11-28) | Same breakout on 60/120/240/360/480-hour channels: no ladder beats the live 360h rule on 2017-22 -> FAILED; WATCH: adding a 240h rung (+0.157R, beats random longs every period) doubles gold trades/money but its 2017-22 edge is thin. Note: a fresh bot backtest gives the 360h rule +0.25 / +0.44 / +0.54R (build / check / exam), with 2017-22 profit mostly 2019-20 |
| More Crypto Online Elliott 'one-two setup' (`results/MCO_ELLIOTT_PLAN.md`, 2026-11-28) | His method from 14 videos (wave 1 = 5 sub-waves, buy the ABC wave-2 pullback into 50-78.6% on a break of the B high, stop under 78.6%, targets 1.0 / 1.618 x wave 1): 1h first look +0.46R on only 33 trades; on 22 markets x 12 variants 0 pass (15m loses; 1h rare and negative in 2023-24). No track record published by him -> FAILED |
| The Trading Channel (`results/TTC_PLAN.md`, 2026-11-28) | 58 of his videos screened: 50 repeat tested ideas, one template (trend or level + candle trigger, stop 1 ATR, target 1.4R). His core pullback + candle and break-and-retest, his false-breakout fade and harmonic Gartley / Cypher, 15m / 1h / 4h on 11 markets: 0 of 12 pass. His templates are about 0.00R even before costs; harmonics have a small pre-cost edge (15m +0.11R) that the spread wipes out; gold negative or flat on all -> FAILED |
| Adaptive picker (`results/ADAPTIVE_PLAN.md`, 2026-11-28) | 102 standard rules x 22 markets; every quarter trade the last 2 years' best 2 per market, blind 2019-26: +0.02R t 0.6 (gold +0.10R, 7 majors +0.05R). Recent winners stop winning -> FAILED |
| Deep history 2010-2016 (`results/DEEP_HISTORY_PLAN.md`, 2026-11-28) | The 28 gold / FX rules that held up 2017-26, run on older MT5 hourly data: only USDJPY 1h Keltner long passes both eras (about $12/mo, rides the yen's falls; WATCH). Gold trend rules about -0.05R in 2013-16; the live bot rule +0.04R then vs +0.35R in 2017-26 -> its edge needs a gold bull market |
| FX crosses (`results/CROSSES_PLAN.md`, 2026-11-28) | 21 XM crosses + majors + gold, 16 years of hourly data, 102 rules: 0 survive the 2011-18 build stage -> FAILED |
| Gold bull-market switch (`results/GOLD_REGIME_PLAN.md`, 2026-11-28) | Trade gold trend rules only above the 250-day average: worse in 2013-16 (-0.22R vs -0.05R) -> FAILED |
| Cross-market lead-lag (`results/LEADLAG_PLAN.md`, 2026-11-29) | One market's big daily move -> trade another market for 1 or 5 days, follow or fade, 22 markets (462 pairs, 3,696 rules), 2011-2026 daily bars: 0 pass; every pooled family negative in 2011-18 (about zero even before costs) -> FAILED |
| XM Ultra Low account (`results/ULTRA_LOW_PLAN.md`, 2026-11-29) | XM's own tables: Ultra Low spreads are 20-60% below Standard (gold 3.0 vs 5.5, EURUSD 1.1 vs 2.0, US100 1.97 vs 2.90, BTC 15 vs 40), no commission, no bonus; both accounts offer a micro option (micro contract sizes not published). Re-tested at Ultra Low spreads: 97k scalping setups (5 min-4 h) -> 1 reaches the exam and fails (-0.06R); 102-rule library 0 pass. Income system: $41 -> $46/month on $500, $102 -> $112 on $1,000 -> cheaper, but no new strategy |
| Everything together on $500 (`results/daytrade/portfolio.txt`, 2021-26) | 5 passed bots + US100 + US500 breakouts, fixed $10 a trade: ~$45/month average (median $43), worst month -$152, 68% of months up, worst drop -9%. Reinvesting grows the monthly dollars with the account (backtest compounding numbers are not a forecast) |

### ⭐ Income system: all 7 together (2026-11-27, `results/INCOME_SYSTEM_PLAN.md`, launcher `run_income_system.bat`)
Gold trend + S&P dip-buyer + Japan 225 + crypto Keltner ETH/BTC + US100/US500 volatility breakouts, 2% each on one account
(chosen on 2017-22 over three safer variants, confirmed unchanged on 2023-26). Backtest, fixed size: **$1,000 ~ $102/month**
($96 in 2023-26), every year 2017-2026 positive, 2 of 3 months positive, worst month about -31% of the account. $500 ~ $41,
$2,000 ~ $230, $5,000 ~ $574 a month.

### Portfolio of A + B + C (whole history, in-sample)
Monthly results barely move together (correlations −0.16 to 0.03). To earn **$500/month**
this needs about **$84k at 1% risk** or **$42k at 2% risk** (max drawdown ~14%).
Launcher: `run_portfolio.bat` (demo first).

---

### 🟡 YouTube hunt find: crypto Bollinger breakout + Force Index exit (2026-11-26, batch 4)
| | |
|---|---|
| Source | Quant Tactics, "Bollinger Bands + Force Index ... 6 years" (https://www.youtube.com/watch?v=85aAcgxpiJU) |
| Entry | BTCUSD / ETHUSD 4h (or 8h): close crosses above Bollinger(40, 2.5) upper band while above EMA200 -> buy next open. Longs only |
| Exit | Next open after EMA55 of the Force Index (price change x tick volume) crosses below 0; backup stop 2 x ATR(14) |
| Evidence | 2013-2026, XM costs + swaps: 243 trades, +1.47R/trade, t 4.8 (4.0 grouped by month), both coins and both halves positive; passes with stop 1.5/3 ATR, no EMA filter, a bar-late fill, double spread, 8h bars; beats all 200 random long entries with the same exits (+0.58R) |
| Weak spots | Only crypto (11 markets on 4h: t 2.7, 7/11); 55% of profit from the 10 best trades; 9-loss streak; not yet tested on a hidden period or demo |
| Account | ETH min lot fits $50+; BTC needs ~$560 at 2% risk (2-ATR 4h stop ~ 2.2%) |
| Results | `results/yt_hunt/batch4_results.txt`, `batch4_robust.txt`, code `tools/yt_batch4_test.py` (`bb_force`) |

### 🟡 YouTube hunt find 2: crypto Keltner breakout, middle-line exit (2026-11-26, batch 11)
| | |
|---|---|
| Source | AlgoTrading Strategies (Roman), "Keltner Channel Strategy on Bitcoin" (https://www.youtube.com/watch?v=DhnwMO6bjQg) |
| Entry | BTCUSD / ETHUSD 4h: close above EMA(24) + 2 x ATR(24) while flat -> buy next open. Longs only |
| Exit | Next open after a close below the EMA(24) middle line; no stop in the video (risk measured as 2 ATR) |
| Evidence | XM costs + swaps: 412 trades, +1.10R/trade, t 4.9 (4.2 grouped by month), both coins and halves positive; passes with length 12/36, x1/x3, double spread, 8h bars, a bar-late fill; beats all 200 random long entries with the same exit (+0.22R) |
| Weak spots | Only crypto (other 9 markets flat); second half weaker (+0.47R vs +1.73R); 50% of profit from the 10 best trades; 45% of its trades overlap the Bollinger + Force Index find above (same crypto-trend edge) |
| Account | ETH fits ~$75+ at 2% risk; BTC needs ~$840 at 2% risk |
| Results | `results/yt_hunt/batch11_results.txt`, `batch11_robust.txt`, code `tools/yt_batch11_test.py` (`keltner_mid`) |
| Demo bot (2026-11-26) | `config_eth_keltner.yaml` + `config_btc_keltner.yaml` (strategy `lt_keltner`, H4, 3-ATR backup stop), launcher `run_crypto_keltner.bat`, read-only check `python tools/keltner_signal_check.py`. Bot backtest: ETH 202 trades PF 2.04, BTC 217 trades PF 2.00. BTC skips trades until the account is ~$1,400+ (min lot) |
| Pyramiding (2026-11-30, rounds 20-21) | Add ONE more unit when a close is >= entry + 2 x ATR(24); it has its own 3-ATR stop and leaves with the base trade. At the same worst drop as today (about $23 a unit instead of $33): $101.9 vs $82.9 a month (2017-22), $92.0 vs $75.1 (2023-24), $25.9 vs $17.2 (2025-26). Add-ons +1.10 / +0.89 / +0.50R; add-ons at RANDOM bars lose (-0.12 to -0.29R, 0 of 200 draws match); every trigger +1.5..+3 ATR and both coins improve. Status: failed round 20's pre-registered gate on Sharpe in 2017-22 only (1.27 vs 1.35), passed the 2025-26 follow-up exam (round 21). Bots NOT changed |

**The two crypto finds together** (`results/yt_hunt/crypto_combo.txt`, BTC + ETH 4h 2016-11 -> 2026-11, marked to market, XM costs + swaps):
at 1% risk per trade A = 37.9%/yr, worst drop -18%, Sharpe 1.25; B = 41.8%/yr, -25%, 1.29; both together = 88.7%/yr, -32%, 1.28;
one position per coin = 44.4%/yr, -20%, 1.29 (buy-and-hold 50/50: 78%/yr but -88% drop). Their monthly results correlate +0.74,
so combining adds almost nothing beyond doubling the risk: pick one (B has the mildest worst year, -2%). Every curve leans on
2017 (+180-250%); 2025-26 made only +2..21%/yr. Backtest only: not yet forward-tested on demo.

Watch list from the hunt: Zarattini "noise area" intraday breakout works on the Nasdaq only (US100 +9.3%/yr unlevered,
worst drop -9%, 8 of 9 years up, t 3.0) but not on the S&P 500 and weakens with double spread (t 1.7).

## 3. What does NOT work (tested, failed with real costs)
- Every scalping / 1-minute / 5-minute / tick strategy on every market (the spread eats the edge)
- All 27,580 setups on the 7 forex majors, M1 → D1 (Round 20)
- Every YouTube strategy tested: ICT Silver Bullet, TJR, First Candle Rule, Gold Scalping
  (outside the Nasdaq lead), Market Structure, SMC, supply & demand, order blocks, FVG,
  liquidity sweeps, Elliott Wave, Fibonacci golden zone, EMA 8/13/21 pullback, previous-day
  high/low sweeps, volume, volume profile, and the "indicator tier list" (MACD, RSI, Stochastic,
  Bollinger, Donchian, SMA crosses)
- The user's framework (trend + entry + ATR stop + RR ≥ 1.5) on 22 entry types
- Round 22 (10 more Trading Lab videos): premium/discount supply + liquidity (RR >= 2.5),
  equal-lows sweep + demand, filtered supply/demand (BOS / no inducement / no FVG), candlestick
  control-shift + strength at zones, H4 zone refinement to H1, NY-open AMD + inverse FVG
  ("$1.4 million"), order-flow proxy (absorption + CVD divergence), bare hammer / strength
  candles, Bitcoin power-law corridor ($1 -> $7 vs $246 holding)
- Round 23 (4 Trading Lab videos, plan approved before testing: `results/R23_PROTOCOL.md`):
  MACD "Anti" 3/10/16 (Linda Raschke), RSI 80/20 confirmed on 3 charts (0 setups: almost never
  happens), RSI pullback to 50, false breakouts into higher-timeframe FVGs, FVG with 6 factors,
  plain FVG retests — all negative on all 11 markets
- Round 24 (30 Trading Lab videos, plan written before the full run: `results/R24_PROTOCOL.md`,
  results `results/video_r24/summary.txt` + `extra.txt`): **0 of 301 rule/chart/exit combinations
  passed**, only 20 averaged positive at all. Includes DEMA SuperTrend ("130%"), SSL + CMF ("double
  your account"), 0.88 Fibonacci ("1040%"), RSI scalping, golden-zone / Fibonacci guides, order blocks
  (a look-ahead bug showing 75% wins was caught and fixed), supply/demand, triangles, 7 candlestick
  patterns, confirmation indicators (Donchian ribbon / all-green filters), Larry Williams Donchian 96,
  NY-open sweep + FVG ("$70,536"), smoothed Heikin Ashi, pattern projection ("predicts the future"),
  BNF dip buying, Kullamägi breakouts (54 stocks: median trade −1R, the average rides on one trade).
  Claims checked: MACD long-only trails buy-and-hold on S&P and gold (the video said gold beats it);
  the "best" MACD 2/60/2 makes 4.7%/yr vs 12.5% holding; wider ATR stops get hit less (76% → 64%) but
  still lose; RSI divergence N=2 matches the 81% win rate but on only 22 trades in 15 years; waiting in
  cash when the S&P looks stretched ended level with plain monthly buying (2.63x vs 2.64x)
- Round 25 (7 Trading Lab videos, `results/R25_PROTOCOL.md`, `results/video_r25/summary.txt`): MACD "86% win rate"
  (cross beyond zero + EMA200; real win rate 23–43%), Bollinger(30,2) + RSI(13) and its divergence version,
  1-minute Williams-fractal scalping (−0.62R per trade on M1), Heikin Ashi doji + Stochastic, marubozu levels,
  mean reversion to SMA50, weak vs strong pullbacks, 3 SuperTrends / SuperTrend + EMA200 / + Ichimoku cloud,
  momentum-candle breakouts with a Chandelier trail: **0 of 160 pass; every rule loses in every session**
  (the London + NY overlap is again the least bad)
- YouTube hunt batch 1 (2026-11-26, I find the videos myself; tracker https://claude.ai/artifact/99XTE9udn3QdMNkQWTiZjT,
  `results/yt_hunt/batch1_results.txt`): Williams %R pullback, London breakout on FX, Monday dip, Sell in May (6.5%/yr vs
  10.6% holding), 9 AM VWAP scalp, 3-candle crypto momentum (worked on BTC/ETH early, faded; worse than random elsewhere),
  3-fund portfolio (safer, 8.6%/yr vs 13.4% SPY): all fail. Two SPY dip-buy videos reproduce (QS pullback: 74% wins,
  profit factor 2.9) but are the same family as our proven S&P dip-buyer
- YouTube hunt batch 2 (2026-11-26, `results/yt_hunt/batch2_results.txt`): 52-week-high momentum (worse than random on
  stocks, SPY 4.6%/yr vs 10.6%), Parabolic SAR + EMA200 (90% wins but loses), turn-of-month, Fabian and Faber timing
  (safer, earn less), Oliver Velez 20 MA (loses even with generous fills), Asian range breakout: all fail. Portfolios
  2007-2026: 90/10 stocks/short bonds ~ index investing (9.5% vs 10.2%, passes); Permanent portfolio 6.6%/yr with only
  -18% worst drop (safest); 60/40 7.9%
- YouTube hunt batch 3 (2026-11-26, `results/yt_hunt/batch3_results.txt`): ADX/DMI binary (47-48% right, needs 55.6%),
  UT Bot + Donchian ribbon scalp, RSI-adaptive T3 + Squeeze (approximate), 1.5-ATR candle momentum: all fail.
- YouTube hunt batch 4 (2026-11-26, `results/yt_hunt/batch4_results.txt` + `batch4_robust.txt`): Hull Suite + CMO on the
  S&P 15-min, EMA stack + %B + ADX + AO on ETH 5-min, UT Bot + STC ("99% win rate") scalp, TQQQ/gold/T-bill bands (deeper
  drop than SPY), ETF momentum rotation (since 2015 no better than holding all 13 ETFs equally): all fail.
- YouTube hunt batch 5 (2026-11-26, `results/yt_hunt/batch5_results.txt` + `batch5_robust.txt`): Turtle Soup (looked great
  on daily bars, but replayed hour by hour 75% of fills are stopped out the same day: loses on all 11 markets), Laguerre RSI
  pullback, SSL + Kijun + Waddah Attar, Connors RSI intraday FX, S&P 5-min momentum pullback, TQQQ DCA with a 200-day rule
  (ends level with plain TQQQ buying, same -82% drop), Bollinger mean reversion with a 4h trend filter: all fail.
- YouTube hunt batch 6 (2026-11-26, `results/yt_hunt/batch6_results.txt`): VWAP + MACD crypto momentum (BTC+ETH H4 +3.0R
  avg but only 74 trades, t 1.5, nearly all in the first half), 1-min gold EMA 50/200 pullback (-0.20R), Bollinger band-to-band
  with no stop (60% win, losers run: -0.49 ATR/trade), S&P hourly Bollinger 30 + RSI 13 (-0.06R), Renko z-score mean reversion on
  crude oil (-0.09R, smaller bricks worse), index rate-of-change timing (halves SPY's drop but gives up 1.3-2.9%/yr): all fail.
- YouTube hunt batch 7 (2026-11-26, `results/yt_hunt/batch7_results.txt`): EMA 10/34 + momentum on the Nasdaq (t 0.5),
  All-Weather portfolio (6.4%/yr, -23% worst drop vs SPY 10.6%, -55%: calm but -4%/yr), 1-min Fibonacci 0.618 scalp (spread > stop
  on M1), 1-min Ichimoku + Hull, Wyckoff spring/upthrust: all fail. Rayner Teo's Bollinger 200/4 stock breakout, re-tested on
  today's 503 S&P 500 stocks 1995-2026 (`results/yt_hunt/rayner_sp500.txt`): 24.0%/yr, -39% worst drop, Sharpe 1.01 vs holding the
  same 503 equally 18.9%/yr, -52%, 1.17 -> more return, smaller drop, but lower Sharpe: misses the bar (survivorship-biased universe).
- YouTube hunt batch 8 (2026-11-26, `results/yt_hunt/batch8_results.txt`): fractal breakout + 200 MA (-0.11R H1, -0.21R M15),
  Power of Stocks 5 EMA alert candle (-0.2 to -0.3R on S&P/Nasdaq): fail. 6 of 10 videos were repeats of tested families
  (London breakout, Turtle/Donchian, MACD + 200 EMA x2, swing-failure fade, Donchian 20).
- YouTube hunt batch 9 (2026-11-26, `results/yt_hunt/batch9_results.txt`): VWAP + EMA600 + Alligator pullback (-0.40R M5),
  ADX > 50 trend swing (BTC H1 +1.3R but t 2.0, front-loaded; 11 markets flat), RSI/EMA(RSI) cross + engulfing (our engine
  reproduces the video's own losing test: 234 trades, 30% win), gold H4 swing-point breakout 6R (-0.44R): all fail.
- YouTube hunt batch 10 (2026-11-26, `results/yt_hunt/batch10_results.txt`): Larry Williams volatility breakout (open +- 0.5 x
  yesterday's range) on US100 M15 2022-26 +0.06R t 2.7, every year positive, but flat on US100 H1 2016-2022 (t 0.7) and loses on
  other markets -> fail (watch the Nasdaq only). Keltner breakout (t 2.4, 5/11), inside bar, Heikin Ashi + MFI (78% win, still
  loses), RSI + ADX, Parabolic SAR + Alligator, bullish engulfing (no next-day edge), stochastic 55 at levels, Alligator scalp: fail.
- YouTube hunt batch 11 (2026-11-26, `results/yt_hunt/batch11_results.txt`): double CCI, Follow Line + HMA + Choppiness: fail.
  Volume RSI dip-buying works on SPY/QQQ (t 4.5/5.6) but is the same family as the proven S&P RSI(2) dip-buyer (2A).
- YouTube hunt batch 12 (2026-11-26, `results/yt_hunt/batch12_results.txt`): NR7 breakout (US100 t 2.5, 11 mkts t 1.9), turn of
  the month (t 2.0, faded since 2000), walk-forward pairs trading on S&P 500 stocks (t 0.9), TTM Squeeze, S&P gap fade: fail.
  Turnaround Tuesday works on SPY (t 5.2) but is the S&P dip-buying family (2A) again.
- YouTube hunt batch 13 (2026-11-26, `results/yt_hunt/batch13_results.txt`): TQQQ volatility switch (vol20 < 30% -> 3x QQQ):
  28%/yr vs QQQ 8% 1999-2026 but -77% worst drop (2008) and worse than plain QQQ on risk since 2010 -> watch only. Santa Claus
  rally (SPY t 3.1 but beats only 91% of random windows), OPEX week, BTC/ETH ratio switching, 4-lower-highs reversal: fail.
- YouTube hunt batch 14 (2026-11-26, `results/yt_hunt/batch14_results.txt`): holiday seasonals (Russell rebalance IWM t 2.8 best),
  SPXU Heikin Ashi shorting (-91%), BTC SMA 2/116 (curve-fitted; long-only ~ buy-and-hold), gold Wednesday triple-swap capture
  (spread + reopen move -$180/lot vs +$50 swap): fail. TLT month-end from the 7th-last day: t 3.8, 4.9%/yr -> confirms the bond seasonal.
- YouTube hunt batch 15 (2026-11-26, `results/yt_hunt/batch15_results.txt`): 3-bar expanding momentum (BTC 2h t 2.2, fading),
  StochRSI + EMA stack, 12-1 month stock momentum (worse risk than holding the same stocks): fail. DCA vs buy-the-dip vs January
  lump sum on SPY 1996-2025 reproduced: lump sum $1.19M > dip (10%) ~ DCA $1.16M; deeper dip triggers lose.
- YouTube hunt batch 16 (final, 2026-11-26, `results/yt_hunt/batch16_results.txt`): weekly swing failure pattern (BTC: 36% of
  SFPs reach +10%, not 91%), 50% candle retracement entry: fail. **Hunt complete: 160 videos, see `results/yt_hunt/FINAL_REPORT.md`.**
- YouTube hunt batch 17 (2026-11-26, search round 4: 80 new terms, registry 19,435 videos; `results/yt_hunt/batch17_results.txt`):
  pivot points fade/breakout (-0.24 to -0.34R, 0/11), KAMA slope turn/pullback (best H4 ER>0.6 -0.03R), Darvas box on S&P 500 stocks
  weekly (+0.58R but random buys with the same exits +0.78R: no entry edge), QQE + Connors RSI data-mined EA (EURUSD t 0.5), Patrick
  Wieland 15-min opening range with swing trail (US100+US500 M15 +0.04R t 1.2; M5 only the 5 best days pay), grid trading (0 of 16
  years positive on EURUSD after closing all), small-cap value ETFs (deeper drop, lower Sharpe than SPY): all fail. Livermore 52-week-high
  rule reproduced (SPY 7.5%/yr vs 10.5% hold) = duplicate family.
- YouTube hunt screen (round 4 pool of 693 titles that may hold a new rule; 1,416 more set aside by title as tested families,
  tutorials or untestable; `tools/yt_family_screen.py`, transcripts screened by helper agents into `results/yt_hunt/screen/`).
  Batch 18 (`results/yt_hunt/batch18_results.txt` + `batch18_robust.txt`): failed opening-range fade + Williams VIX Fix (70% win,
  -0.01R), Gann Square of 9 (-0.05 to -0.14R, 0/11), gold with a Treasury filter (3 of 7 checks), crypto 4-week momentum (7 of 16
  checks; +0.74 correlated with the Keltner pass): fail. Risk parity with a vol target: PASS (investing, see section 1).
  Batch 19 (`results/yt_hunt/batch19_results.txt`): gold 5-min NY-open fade (+0.04 to +0.09R on 26-50 trades, t < 1), yen SMA60
  slope turn (62% win but -0.08R; 11 markets +0.01R), trendline break through swing points (H4 -0.07R, H1 -0.12 to -0.16R, 0/11): fail.
  Batch 20 (`results/yt_hunt/batch20_results.txt`): Coppock Curve timing on SPY (5.2%/yr vs 10.5% hold), ZigZag channel trend on FX H1
  (-0.5 to -3.3R per 2 ATR, worse than random): fail.
  Batch 21 (`results/yt_hunt/batch21_results.txt` + `batch21_robust.txt`): 14-bar extreme fade on FX M15 (-0.05R), Minervini trend
  template + contraction breakout on S&P 500 stocks (+0.13R vs random +0.07R, but grouped by month t 1.8 and a 10-stock portfolio
  4.5%/yr vs 18.1% holding the same stocks), oil Thursday/Friday weekday rule (t 0.7): fail.
  Batch 22 (`results/yt_hunt/batch22_results.txt`): Gold Concord multi-currency gold breakout (t 0.8-1.3; the plain dollar 10-day
  breakout does better, +0.12R t 3.2 = the gold trend family 2B), 15-minute opening candle fade (61% win, -0.08R): fail.
  Batch 23 (`results/yt_hunt/batch23_results.txt`): prior-day range breakout on gold (stop inside the noise: 3-13% win), Market
  Facilitation Index dip entry on SPY (t 3.9, but random entries with the same "close above yesterday's high" exit do nearly as well;
  beats only 86% of them): fail.
  Batch 24 (`results/yt_hunt/batch24_results.txt`): Bitcoin halving cycle (hold 6 months before to 18 months after): 2016-26 87.9%/yr,
  -56% vs holding 60.9%, -83%, but only 3 cycles and trails holding from 2013 -> WATCH, not provable.
  Batch 25 (`results/yt_hunt/batch25_results.txt`): breadth-scaled inverse-volatility allocation, Keller style (6.5%/yr, -19% vs SPY
  11.2%, -51%; lower Sharpe than SPY and 60/40; 0 of 6 checks): fail.
  Batch 26 (`results/yt_hunt/batch26_results.txt`): moon-phase timing on SPY (6.2%/yr vs 10.6%; half-month difference t 1.1): fail.
  Batch 27 (`results/yt_hunt/batch27_results.txt` + `batch27_robust.txt`): VIX-spike S&P entries work (t 4.2, beat 100% of random
  entries) but 78% coincide with RSI(2) dip days = the proven dip-buyer family (2A); regression slope + centre of gravity on BTC + ETH
  daily (+0.50R, t 3.3, +0.54 correlated with Keltner, only 5 of 13 variants reach t 3, 2021-26 t 1.7) -> WATCH; The Strat: fail.
  Batch 28 (`results/yt_hunt/batch28_results.txt`): the 23 tested videos of batches 18-27 were re-transcribed with Whisper
  medium.en and the coded rules checked against the speaker; 6 differed (90% scalp trend chart, yen stop/target, ZigZag
  inside-out signal, Minervini contraction pattern, candle-fade stop, The Strat four-index inside bar). All 6 re-tests fail ->
  verdicts unchanged. Closest: faithful Minervini VCP with a 50-day-average exit, t 2.7 (t 2.1 counting only joined members).
  Batch 29 (search round 5, `results/yt_hunt/batch29_results.txt`): Elder Triple Screen (SPY +0.14R t 1.8, beats 76% of random
  entries, 2.1%/yr vs 10.5% hold; XLK t 1.3; 11 markets D1 -0.09R), Elder Force Index pullback 4h/1h (USDJPY -0.11R, 11 markets
  -0.18R), COT managed-money weekly change trend-follow (20 commodities, -0.20% per week-trade, t -4.7, worse than a coin),
  COT speculator crowding fade (5 markets, t -0.3), COT net z-score on copper (t 1.8 best, loses to random entries): all fail.
  Batch 30 (search round 6, `results/yt_hunt/batch30_results.txt`): Gotobi days USDJPY (03:00-10:00 Tokyo, +1.4 bp t 1.8,
  2022-26 -3.3 bp): fail. Presidential election cycle (S&P from October of the midterm year to the end of the pre-election year):
  1928-2026 t 2.5, best of 48 windows, Sharpe 0.35 vs 0.26, but SPY 1993-2026 t 1.8 and 6.8%/yr vs 10.6% hold -> WATCH.
  Batch 31 (search round 7, `results/yt_hunt/batch31_results.txt`): January barometer (t 1.6), first-half return filter (t 1.3),
  last-half-hour Nasdaq momentum (US100 M15 -0.09R t -3.9; US500 too): all fail.
  Batch 32 (round 8): close-rank dip then new 10-day closing high (SPY t 0.8, worse than random entries): fail.
  Batch 33 (round 9): fade yesterday's daily candle at the open (US100 +0.056R t 2.3, long side = dip-buy family; other
  indices and gold flat/negative): fail.
  Batch 34 (rounds 10-12: gold, US indices, FX + crypto; 107 videos screened, `results/yt_hunt/batch34_results.txt`):
  WaveTrend cross-up BTC/ETH 4h (loses), BTC daily SMA50 + EMA7 + RSI(2) > ADX(2) (+$1.42 a trade, t 2.3, near miss,
  overlaps the BTC trend bot), Schaff Trend Cycle + EMA200 5-min scalp (-$1.83 a trade): fail.
- Confluence setups, EMA universe (5,760 combos), macro filters, US single stocks, broad
  multi-market trend following, BTC breakouts, presidential cycle timing

## 3b. News (jobs report, CPI, Fed) — tested 2026-11-22
Plan `results/NEWS_PROTOCOL.md`, official dates `data/news_events.csv` (BLS + Federal Reserve),
code `tools/news_study.py`, results `results/news/summary.txt`. 2016–2026, 11 markets, real costs.
- **Size is predictable**: the release hour moves 2–5x a normal hour (Fed hour on forex ~5x). Weeks
  with news move only ~10% more than weeks without.
- **Direction is not**: following the first spike loses on every event and almost every market
  (−0.06 to −0.10 of a day's range per trade after costs); fading it has no edge either.
- **Pre-Fed drift** (buy the day before, sell before 14:00): Nasdaq +0.14 day-range (t 2.9) on hourly
  data, but only t 1.4 on daily data 2011–2026 and nothing on the S&P → not proven, ~1.5%/yr at best.
- **Bots**: S&P dip-buyer trades held over a news day average −0.02R vs +0.11R otherwise (t 2.1, a
  hint only); gold trend still earns on news days → do not filter gold.
- **Round 2, 10 deeper ideas** (`results/NEWS_PLAN_2.md`, `tools/news_study2.py` / `news_study3.py`, results
  `results/news/summary2.txt`, `summary3.txt`; ForexFactory forecast history 2016–Apr 2025 + Investing.com 2026 in
  `data/forecasts/`, 89 Fed statements in `data/fomc_statements/`): 268 variants. Market agreement, trend filter,
  next-days drift, Powell press-conference fade, pre-release straddle (2025–26: −0.16, t −5.9), Fed wording score,
  quiet-before-news, machine-learning combo (−0.05, t −3.4): **no edge**. The real surprise (actual − forecast)
  is priced in the first 15 minutes (first bar agrees 82% CPI / 71% jobs); trading it 15 min later: +0.08
  (t 3.6) in 2022–24 but −0.04 on 12 hidden CPI releases → fails.
- **One hint to watch**: on the biggest 20% of Fed-day reactions, following the 14:00 move from 15:00 to the next
  day's 16:00 made money on 70% of Fed days 2016–24 and 5 of 6 in 2025–26 (+0.49 day-range per day), but
  only t 1.8 / 1.6 counted per Fed day and 3–4 signals a year → demo-watch only, not proven.
- **Round 3 (2026-11-22, `results/DEEP_DIVE_PLAN.md`)**: all 4,819 ForexFactory high-impact events, 8 currencies
  (`tools/news_ff.py`, `results/news/summary_ff.txt`): 36 rule x stop/target versions, **0 with 60% wins and profit**.
  The release candle follows the surprise 62% of the time (+1.4x a normal candle), but 15 minutes later what
  is left is a coin flip (+0.08 candle, 50%) against a 0.44-candle spread.
- **The only real news edge is speed** (`tools/news_ticks.py`, real XM ticks, 7 CPI / jobs releases 2026):
  entering within 1 second of 08:30:00 in the surprise direction wins 91–94% (+52% of the 15-min move); at 1.5 s
  70% and +10%; from 2 s on, a coin flip. XM's own quotes jump 1.0–1.75 s after the release, so this edge =
  trading before the broker's price updates (latency arbitrage): needs a paid millisecond news feed, and
  brokers' terms usually forbid it (profits can be cancelled). Not usable for us.
- Data clock warning: H1 forex 2011–13 is 1 hour early; gold before 2013 and indices before 2016 have
  unreliable intraday timestamps.

## 3b2. Scalping search on 10 years of 1-minute data (2026-11-27, `results/SCALP_SEARCH_PLAN.md`)
- 14 markets x 10 rule families x settings = 6,404 configs, XM recorded spreads, build 2017-22 / check 2023-24 / exam 2025-26.
  **0 pass the build gate** (205 positive after costs, none with luck score 3). Best near-miss GER40 previous-day breakout
  (+0.11R, t 3.0 in 2017-22) lost in 2023-24 (-0.14R). Spread vs 5-minute move: ETH 1.3x, EURUSD 0.69x, BTC 0.52x,
  US500 0.18x, GOLD 0.10x. Exam period left unseen.

- Round 2, day trades on gold + 4 indices (`results/DAYTRADE_SEARCH_PLAN.md`): noise area, volatility breakout, all-day
  ORB, 195 configs: **0 pass**. Closest: US100 volatility breakout k 0.5-0.75 (build t 2.4-2.6, 6/6 years up, 2023-24
  +0.09 to +0.14R) = the Larry Williams watch item again; about $14/month on $500 at 2% even if real.

- Round 3 (`results/SCALP_SEARCH_R3_PLAN.md`): 5- and 15-minute bars, a spread-vs-ATR cost gate, wider stops, each rule
  also pooled across 14 markets: 59,556 configs, 18 pass the build gate, **0 the check gate**. The most consistent
  near-miss (previous-day high breakout, longs, pooled, +0.16R t 3.7 in 2017-22) failed its one watch-item exam in
  2025-26 (-0.10R, 26% of months up). Doubling after a loss (`results/martingale.txt`): wipes out $500 on most trade lists
  (84% within 12 months on the most active one); only the 73%-win S&P dip-buyer survived it.

- Gold + forex search (`results/GOLD_FX_PLAN.md`, 2026-11-27): session-drift holds of 2-8 hours (2,880 configs, 0 pass),
  month-end London-fix USD flow (no edge, -0.07 to -0.31R in 2023-24), the US-index volatility breakout on gold and the 7
  majors at the London / NY opens (16 tries, 0 join; FX breakouts lose, -0.04 to -0.17R). No new gold / FX edge; the gold
  trend breakout stays the only gold pass.

- Replication of passed rules on new XM markets (`results/REPLICATION_PLAN.md`): crypto Keltner on 51 more coins fails as a
  group (XM alt-coin costs are huge; only XRP t 2.3), gold trend on silver / platinum / palladium / oil / gas: none, US-index
  breakout on US2000: none, TLT month-end on XM's TLT CFD: costs ~1.1% per trade, not viable. Nothing added.

- Gold levels search (`results/GOLD_LEVELS_PLAN.md`): objective Fibonacci pullbacks, support/resistance rejections and
  break-and-retest on gold M15 / H1 / H4 with spreads and swaps: 234 configs, **0 pass**; even before costs they are flat
  or negative (Fib -0.07R, S/R -0.01R, retest 0.00R). No edge in drawn levels on gold.

- Round 4 (`results/SCALP_SEARCH_R4_PLAN.md`): the same families on 1-hour / 4-hour bars, 14 markets, real spreads: 37,263
  configs, **0 pass**. FX mean reversion loses its edge as the bars grow (best +0.04R); the only high t-scores are ETH
  hour-of-day holds that lived on one or two crypto-boom years.

## 3c. Scalping deep dive (2026-11-22, `tools/scalp_deep.py` → `results/scalp_deep.txt`)
- Real XM Standard spreads (ticks, Jul–Nov 2026) vs the typical 1-minute move at the cheapest hour:
  EURUSD 118%, GBPUSD 105%, USDJPY 89%, BTC 62%, US500 27%, GOLD 19%, US100 15%. A 1:1 forex scalp with a
  stop of 2x the 1-minute range must win 72–79% just to break even.
- Random 1:1 scalps (cost of trading alone): forex M1 −0.5 to −0.97R per trade; gold / US100 / US500 M5
  −0.04 to −0.10R. Only gold and the US indices on M5 are even close.
- $10–20 a day: with a (so far unfound) +0.05R edge, 5 trades/day at 2% risk needs about $2,000–4,000 for
  $10–20/day; the proven bots make ~$1.6/day (S&P) and ~$6.7/day (gold) per $10,000 on average.

## 3d. Sessions (2026-11-22, plan `results/SESSION_PLAN.md`, `tools/session_study.py` → `results/session_study.txt`)
Sessions in NY time: Asia 19–03, London 03–08, Overlap 08–12, NY afternoon 12–17.
- **Cheapest session for every market is the London + NY overlap (08–12 NY)**: e.g. EURUSD spread = 53% of a
  5-min move (111% in Asia), US100 8%, GOLD 9%. Asia and the 17–19 rollover are the most expensive.
- Random scalps lose least in the overlap (M5 gold −0.08R, US100 −0.07R, US500 −0.08R; forex −0.24 to −0.33R).
- **All 309 intraday rules from rounds 21–24 split by session (1.5 million trades, 1,410 cells): 0 pass**; best
  luck score 2.2. The overlap and NY afternoon have the most positive cells (10%) vs Asia / London (3–4%).
- Gold trend bot: NY-afternoon entries −0.05R vs +0.35R the rest (t 1.8 only, and positive since 2021) → no change.

## 4. Risk per trade matters as much as the strategy
Monte Carlo of the S&P dip-buyer's real edge (73% wins, +0.084R/trade), $100 start, 500 trades
(`tools/video_r22_extra.py`):

| Risk per trade | Median final | Median max drawdown | Chance of a 50%+ drop |
|---|---|---|---|
| 2% | $227 | 18% | 0% |
| 5% | $628 | 41% | 22% |
| 10% | $1,941 | 69% | 96% |
| 20% | $1,790 | 95% | 100% |

**2026-11-18: all 6 bot configs set to a flat 2% per trade** (no step-up; `bot/config.py`
defaults too). Catch: the broker's minimum lot can risk more than 2% on a small account, and the
bot skips a trade when the minimum lot risks over 1.5x the intended amount. **Standing check:
`python tools/lot_check.py --risk 2 --account <size>` → `results/LOT_CHECK.md`** (live bots +
all 7 FX majors, gold, BTC, S&P 500 on M5–D1). Account needed at 2% (2026-11-19):

| Bot | Account needed at 2% |
|---|---|
| Japan 225 pullback (D1) | ~$100 |
| S&P 500 dip-buyer (D1) | ~$830 |
| Gold opening range (M15) | ~$630 |
| Gold 30-minute bots | ~$1,040–1,460 |
| Gold trend (H1) | ~$1,620 |

Gold is the most expensive market to trade small (1 oz minimum); FX majors, BTC and the
S&P 500 on M5–H4 fit even a $300 account.

## 5. The honest bottom line
- Fast trading loses after costs. Slow trading can win, but only a little.
- Small account + small edge = small money. A trading salary needs tens of thousands in capital.
- The surest wealth builder found here is plain monthly index investing.
- Before any real money: run A (+ B, C, D) on the **demo account** for 1–2 months and compare
  with these numbers (`tools/forward_report.py`).
