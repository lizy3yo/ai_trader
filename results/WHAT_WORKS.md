# What works — master log (updated 2026-11-23, after round 25)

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

### ❓ D. Nasdaq lead: promising, NOT proven yet
| | |
|---|---|
| Rule | "Gold Scalping" video entry (1-hour + 15-minute trend, 15-minute zone, 1-minute sweep + close back) on **US100Cash**, with the usual exits: stop 1.5 × ATR(15-minute), target 1.5 × stop, EMA200 direction, flat 16:00 NY |
| Result | 341 trades, +0.223R/trade, luck score 3.4, positive in all 9 stop/target settings and every month Jul–Nov 2026 |
| Why not proven | Only 4 months of data; best of ~900 combinations; loses on the S&P 500 |
| Recheck 2026-11-24 | `results/NASDAQ_LEAD_CHECK.md`: code clean (no look-ahead); best of 1,782 combinations (luck alone
  gives a best score ~3.9, it has 4.0); per-day luck score 2.3; loses on 10/11 markets incl. S&P. Fresh days Nov 12–23:
  +0.25R on 38 trades (S&P also +0.26R those days → likely market conditions) |
| Next step | Demo forward test, ~60 trading days; keep if avg > +0.05R and per-day luck score >= 2 |

### Portfolio of A + B + C (whole history, in-sample)
Monthly results barely move together (correlations −0.16 to 0.03). To earn **$500/month**
this needs about **$84k at 1% risk** or **$42k at 2% risk** (max drawdown ~14%).
Launcher: `run_portfolio.bat` (demo first).

---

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
