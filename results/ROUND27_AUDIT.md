# Round 27: audit of the test engine (2026-11-30)

The user asked: "there's no way most of that doesn't work, maybe you are missing something, dive deeper".
So this round tests the testing machine itself (rounds 7-26 share it: `tools/round7.py`, `intraday_r6.load_min`,
`round9.load_h1`, `round20.load_h4`, `round14.trade`), not a new strategy.

Two passes were made independently:
- My own checks: costs, swaps, time zone, and every round re-run under four cost settings.
- A fresh-eyes code review by a separate agent, given only the code and the data.

Tool: `tools/round27.py` re-runs any round under four cost settings (net / today / noswap / gross) into
`results/round27/<mode>/`; the published `results/roundN/` files are left as they were. The fix is in `tools/round7.py`.

## 1. What was wrong

| # | Problem | Where | Effect |
|---|---|---|---|
| 1 | **Gold / silver / FX swaps not scaled by price.** Today's swap in $ per ounce was charged for all of history. Gold long is -$0.786/oz/night: 7%/yr at today's $4,070, but **23%/yr at 2017's $1,250**. The live bot engine (`bot/backtest.py`, `swap_ref_price`) already scales; the research engine did not. | `round7.swap_cost` | Multi-day gold longs too negative by up to ~0.1R a trade (gold trend 2017-22: $5.1 → $10.5 a month); gold/silver ratio by 0.3-0.6R; gold shorts slightly flattered. Intraday ideas: none. |
| 2 | **Swap nights labelled one day early.** Monday's rollover was skipped, a phantom Saturday one was charged, and the triple swap landed on Thursday instead of Wednesday. Weekly totals were right. | `round7.swap_cost` | About ±0.007R a trade on average. |
| 3 | **Old XM spreads used for 2017-22.** Cost = max(recorded spread, today's spread). For gold and crypto the recorded spreads of 2017-21 were far wider than today: BTC 0.8-1.3% of price in 2018-20 (today 0.065%), ETH 1.4-1.7% (today 0.21%), gold $0.40 at $1,250 (3x today's share of price). A trader today pays today's costs. | all loaders | BUILD-period results for gold and crypto too negative: about 0.1R a trade for crypto 4-hour ideas, much more for scalps. CHECK / EXAM barely affected. |
| 4 | MT5's bar "spread" is the **minimum** spread inside the bar (matched to tick files: 99-100% of minutes). The average tick spread is 5-15% higher, and 2-3x higher in the rollover hour. | all loaders | Results slightly too **optimistic** (about 0.1 x spread a trade). Opposite direction to 1-3. |

Checked and correct (both reviews): bid/ask fills (longs buy the ask, shorts buy back at the ask, spread once per
round trip), stop handling and gaps, the Athens → New York clock (the weekly open lands on 17:00 New York in 508 of
510 weeks), no look-ahead (signals on closed bars, fills at the next open, rolling windows lagged), trade directions
(fades use -sign, basket weights right), R units, t-stats, monthly Sharpe, drawdowns, period filters. The research
engine reproduces the live crypto Keltner bot's own backtests (2017-22 $82.9 vs $84.3 a month, same worst drop).

## 2. Spreads are XM's real numbers

Recorded XM Standard spreads, last 12 months (what the tests charge today): EURUSD 1.9 pips, GBPUSD 2.1, USDJPY 2.1,
USDCHF 2.3, AUDUSD 2.3, USDCAD 2.7, NZDUSD 2.8, gold $0.40, silver $0.066 (0.14% of price), BTC $50 (0.065%),
ETH $4.9 (0.22%). Published XM Standard figures are in the same range (EURUSD ~1.2-2.0, gold ~0.35).
XM's swaps today: gold long -7%/yr, silver long -11%/yr, BTC long -15%/yr of the position.

## 3. Every round re-run with corrected costs

Settings: **old** = as published; **swaps fixed** = fix 1 (price-scaled swaps); **today** = fixes 1-2 plus each year's
spread scaled down to today's spread / price (keeps rollover and news spikes, never raises a spread); **zero** = no spread,
no swaps. Average R a trade, 2017-22 (2023-24 in brackets); 1R = $33.

| Round / idea | old | swaps fixed | today | zero cost | verdict |
|---|---|---|---|---|---|
| 22 A1 crypto short, no filter | +0.08 (-0.07) | +0.08 (-0.07) | +0.19 (-0.06) | +0.23 (-0.00) | fail: loses in 2023-24 at any cost |
| 22 A2 crypto short, daily bear filter | +0.35 (-0.26) | +0.35 (-0.26) | +0.49 (-0.25) | +0.53 (-0.19) | fail (same) |
| 22 A3 crypto short, 4h EMA200 filter | +0.23 (-0.07) | +0.23 (-0.07) | +0.35 (-0.06) | +0.39 (-0.00) | fail (same) |
| 22 B1 gold short | +0.13 (-0.11) | +0.11 (-0.13) | +0.11 (-0.13) | +0.14 (-0.15) | fail |
| 22 B2 gold short, bear filter | +0.09 (+0.55, 7 trades) | +0.07 | +0.07 (+0.54) | +0.06 (+0.52) | fail (48 trades, t 0.4) |
| 23 A1 gold volatility jump, 5 days | -0.01 (+0.05) | +0.05 (+0.08) | +0.06 (+0.08) | +0.09 (+0.12) | fail: no better than random days |
| 23 A2 gold volatility jump, vol exit | -0.01 (+0.10) | +0.06 (+0.15) | +0.06 (+0.15) | +0.10 (+0.20) | fail: +$2 a month, t 0.9 |
| 23 A3 crypto volatility jump | +0.16 (+0.11) | +0.16 (+0.11) | +0.18 (+0.11) | +0.20 (+0.14) | fail: beats random 92%, not 95% |
| 23 B Friday fade (FX + gold) | -0.23 (-0.23) | same | -0.22 (-0.23) | -0.06 (-0.07) | fail: loses before costs |
| 23 C London lunch reversal | -0.21 (-0.19) | same | -0.20 (-0.19) | -0.01 (+0.01) | fail: zero before costs |
| 24 A USD basket trend | -0.21 (+0.09) | -0.21 (+0.10) | -0.21 (+0.10) | -0.09 (+0.24) | fail: loses before costs |
| 24 B1 gold/silver ratio trend | -0.47 (-0.55) | -0.13 (-0.43) | -0.06 (-0.42) | +0.18 (-0.27) | fail: loses in 2023-24 at any cost |
| 24 B2 gold/silver ratio, slow | -0.82 (-0.98) | -0.22 (-0.81) | -0.15 (-0.80) | +0.22 (-0.60) | fail (same) |
| 25 A1 crypto volume burst | +0.68 (+0.54) | same | +0.77 (+0.55) | +0.84 (+0.62) | fail: random buys above the 24-bar average make +0.43 |
| 25 A2 crypto volume burst x3 | +0.35 (+1.51) | same | +0.86 (+1.52) | +0.94 (+1.60) | fail: 21 trades, beats random 78% |

Earlier rounds at today's costs (`results/round27/today/`): rounds 7, 8, 9, 11, 12, 14, 15, 18, 19, 21: **no verdict
changes**. Notable moves: Bitcoin CME-gap fill 2018-22 -0.50R → -0.13R (still loses); crypto weekend-gap continuation
2018-24 -0.08R → +0.38R but -0.28R in 2025-26 (still fails); gold trend ensemble 2017-22 -$5.7 → +$9.0 a month (still
behind the gold bot); round 19 gold dip-buyer -0.04R → -0.01R.

Scalping / day-trading searches on GOLD, BTC, ETH at today's spreads (`results/round27/scalp_today.txt`):

| Search | Setups | Pass 2017-22, old → today | Pass 2017-22 and 2023-24, old → today | Median setup 2017-22, old → today |
|---|---|---|---|---|
| 5 / 15-minute bars (round 3) | 11,904 | 0 → 3 | 0 → **0** | gold -0.08R → -0.04R, BTC -0.05 → -0.03, ETH -0.07 → -0.05 |
| 1-hour / 4-hour bars (round 4) | 7,905 | 0 → 6 | 0 → **0** | gold -0.02R → -0.01R, BTC -0.05 → -0.01, ETH -0.04 → -0.02 |

## 4. The bots that already pass get better

| At $33 a trade, $ a month (worst drop) | 2017-22 old → today | 2023-24 old → today | 2025-26 |
|---|---|---|---|
| Crypto Keltner bots (BTC + ETH) | $82.9 (-$278) → **$93.8 (-$202)** | $75.1 → $76.1 | $17.2 (same) |
| Gold trend (360-bar breakout, research copy) | $5.1 (-$370) → **$11.4 (-$295)** | $23.6 → $26.2 | not rerun |
| Crypto second leg (round 26) | $56.0 (-$192), t 2.81 → **$66.1 (-$138), t 3.14** | $53.9 → $57.1 | $21.5 → $21.6 |

One verdict moves the other way: round 20's pyramiding (P1) passed 2017-22 because it beat the base bot on Sharpe. At
today's costs the base bot improves more (Sharpe 1.52 vs 1.42), so P1 no longer passes that step, although it still makes
more money at equal drop ($111.8 vs $93.8 a month). The second leg as its own bot still passes, more clearly.
The live bots' own backtests (`bot/backtest.py`) already scaled swaps by price, so their published evidence was not hit
by fix 1; it still uses the old wide spreads, so it is conservative.

## 5. Why most ideas fail (it is the market and the costs, not the machine)

1. **No edge before costs.** With spread and swaps set to zero, 11 of the 18 round 22-25 ideas lose money or make ~0 in
   2023-24 (Friday fade, London lunch, dollar basket, gold/silver ratio, crypto shorts, gold shorts). No cost model can
   rescue them.
2. **Costs eat small edges.** XM Standard forex spreads (1.9-2.8 pips) are 15-20% of a typical 1-2 hour move: an intraday
   forex idea needs +0.2R before costs just to break even. Holding gold, silver or crypto for weeks costs 7-15% a year
   in swaps.
3. **Crypto "buy" ideas look good but add nothing.** Being long BTC/ETH while price is above its 24-bar average already
   makes money (random entries +0.4R a trade). Volume bursts, volatility jumps and the second leg profit mostly from that
   same trend, so they move with the Keltner bots (+0.9 correlation) instead of adding new income.

## 6. Rule from round 28 on

Results are judged at **today's XM costs** (setting "today": each year's spread scaled to today's spread / price,
price-scaled swaps on the right days), and any pass must also survive **1.5x today's spread** (covers the minimum-spread
field, fix 4, and rollover-hour fills). The old recorded-spread result is shown next to it.

