# What works — master log (updated 2026-11-15, after round 22)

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
| Next step | Demo forward test only |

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
- Confluence setups, EMA universe (5,760 combos), macro filters, US single stocks, broad
  multi-market trend following, BTC breakouts, presidential cycle timing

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
