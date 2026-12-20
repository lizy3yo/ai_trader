# YouTube strategy hunt - final report (2026-11-26)

Goal (user): find the best trading or investing strategy on YouTube, of any style and from any channel, testing each
unique rule once with real XM costs. Tracker with every video, link, channel and verdict:
https://claude.ai/artifact/99XTE9udn3QdMNkQWTiZjT

## The numbers
- About 12,000 videos found by 186 search terms (three search rounds), scored by title, picked across styles and channel sizes.
- **160 videos analysed in 16 batches**, each one transcribed from its audio (Whisper), rules extracted with quotes, a test
  plan written before any test ran, then tested on the video's own market plus the 11-market standard set (7 FX majors,
  gold, Bitcoin, S&P 500, Nasdaq) with XM Standard spreads and overnight fees. Investing rules on ETFs vs buy-and-hold.
- Verdicts: **6 pass**, 2 watch, 74 fail, 47 duplicates of a family already tested, 30 not testable (rules hidden or
  paid, no rule spoken, or data we do not have).
- Our engine was checked against an independent channel's published test (RSI strategy, batch 9): 234 trades / 30% win vs
  their 238 / 31.9% - it agrees.

**Addendum: search round 4 (2026-11-26/27).** 77 more search terms took the registry to 19,435 videos.
- Batch 17 (10 new-family videos: pivots, KAMA, Darvas, Livermore, QQE + Connors RSI, Wieland opening range, grid, small-cap
  value, linear regression, Candle Range Theory): all fail or duplicate.
- Then every remaining title was screened (`tools/yt_family_screen.py`): 2,109 promising titles -> 935 name a family already
  tested, 327 are tutorials, 154 are untestable (options, fundamentals, other countries' stocks) -> **693 left**. All 693 were
  transcribed from audio (Whisper base.en for screening; the 23 tested videos re-transcribed with medium.en) and read by helper
  agents against `TESTED_FAMILIES.md`: 367 duplicates, 302 not testable / not a strategy, **24 new rules -> batches 18-27**.
- New result: **risk parity with a 10% volatility target** (SPY/TLT/GLD) passes as an investing plan (batch 18, see #4b below).
- Watch list additions: Bitcoin halving cycle (only 3 cycles), regression-slope + centre-of-gravity crypto trend (t 3.3 but
  fragile, 2021-26 t 1.7). VIX-spike S&P entries work but are the proven dip-buyer again.
- Everything else failed: Gann, pivots, KAMA, trendlines, ZigZag channels, Coppock, Minervini, moon phases, oil weekdays, grid,
  opening-range fades, prior-day breakouts, Gold Concord, Keller-style allocation, MFI and more.
- What is left unread: about 15,000 titles that do not mention a strategy, test or rule (score < 5). By that measure the hunt
  has nothing left to analyse; new videos need new search terms.
- Accuracy check: the 23 tested videos were re-transcribed with the full Whisper model (medium.en) and the coded rule compared
  with the speaker's words. 6 rules had been coded differently from what was said; all 6 were re-tested the speaker's way
  (batch 28) and all 6 still fail, so no verdict changed.

**Addendum: search round 5 (2026-11-27).** 104 more search terms (`queries5.txt`: breadth and sentiment timing, COT reports,
newer TradingView indicators, Elder, crypto cycle tools, asset-allocation variants, day-trading setups) took the registry to
**28,923 videos**. 174 promising titles; 32 set aside by eye (tutorials, news, paid EAs); 141 transcribed and screened (1 blocked
by YouTube): 128 duplicates / untestable / no strategy, **6 new rules -> batch 29, all fail**: Elder Triple Screen (SPY t 1.8,
2.1%/yr vs 10.5% holding; 11 markets -0.09R), Elder Force Index pullback 4h/1h (USDJPY -0.11R), COT managed-money change
trend-follow on 20 commodities (worse than a coin flip, t -4.7), Jason Shapiro COT crowding fade (t -0.3), COT
commercials-minus-managed-money z-score on copper (t 1.8 at best, loses to random entries). Passes unchanged.

**Addendum: search round 6 (2026-11-27).** 99 more terms (`queries6.txt`: named traders' setups, market cycles, intermarket
ratios, FX flow timing, crypto quirks, rarer indicators, portfolio methods, ML / sentiment) took the registry to **38,298
videos**. 185 promising titles (99 name a tested family); 56 transcribed and screened: **2 new rules -> batch 30**.
Gotobi days on USDJPY (buy 03:00 Tokyo, sell at the 9:55 fix): +1.4 bp per morning after spread, t 1.8, and faded to -3.3 bp
in 2022-26 -> fail. Presidential election cycle (hold the S&P from October of the midterm year to the end of the pre-election
year): 1928-2026 window months +1.22% vs +0.40% (t 2.5), the best of all 48 possible windows, smaller drawdowns, but misses the
t 3 bar and lags holding SPY since 1993 (6.8% vs 10.6%/yr) -> **watch**. Round 6 found 2 new rules in 56 transcripts: new search
terms now mostly surface ideas already tested.

**Addendum: search round 7 (2026-11-27).** 97 more terms (`queries7.txt`: weekly/monthly levels, folklore indicators, named
portfolios, crypto on-chain, commodity reports, famous CTAs, exits and sizing) took the registry to **46,042 videos**. 426
promising titles (273 set aside by title, 46 by eye); 103 transcribed and screened (4 downloads blocked by YouTube, not forced):
**3 new rules -> batch 31, all fail**: January barometer (S&P 1928-2026 t 1.6; SPY era lags holding), first-half filter
(Jul-Dec after a positive Jan-Jun, t 1.3, no better than holding every Jul-Dec), last-half-hour Nasdaq momentum (US100 -0.09R,
t -3.9).

**Addendum: search rounds 8-9 (2026-11-27).** 152 more terms (`queries8.txt`, `queries9.txt`: single instruments, more
indicators, small-account / prop phrasing, portfolio add-ons, academic anomalies; then scalping-specific phrasing) took the
registry to **56,486 videos**. Round 8: 147 transcribed and screened, 1 new rule (close in the lower half of the 10-day
range, then a new 10-day closing high; SPY t 0.8, worse than random entries) -> batch 32 fail. Round 9: 101 screened, 1 new
rule (fade yesterday's daily candle at the Nasdaq open; US100 +0.056R, t 2.3, the gain is the long side = dip-buy family)
-> batch 33 fail. Separately, three scalping / day-trade searches on 10 years of XM 1-minute data for 14 markets (~66,000
versions; `results/SCALP_SEARCH_PLAN.md`, `DAYTRADE_SEARCH_PLAN.md`, `SCALP_SEARCH_R3_PLAN.md`) found nothing that survives
XM Standard costs; small before-cost edges exist but the spread is larger.

**4b. Risk parity with a volatility target** (Perspicium Analytics, batch 18): 2007-26 10.8%/yr, -21% worst drop, Sharpe 0.95 vs
SPY 10.6%, -55%, 0.73; survives 7 of 10 checks; trails SPY in 2017-26. Needs an ETF broker with margin.

## What passed (ranked for this account)

| # | Strategy | Where | Evidence (XM costs) | Main weakness |
|---|---|---|---|---|
| 1 | **Crypto Bollinger breakout + Force Index exit** (Quant Tactics, batch 4) | BTC + ETH, 4h, longs | 243 trades, +1.47R, t 4.8; survives every check; beats all random entries | crypto only; 2025-26 weak |
| 2 | **Crypto Keltner breakout, middle-line exit** (AlgoTrading Strategies, batch 11) | BTC + ETH, 4h, longs | 412 trades, +1.10R, t 4.9; survives every check | 45% of its trades overlap #1 - same edge; pick one |
| 3 | **TLT end-of-month long** (Quantified Strategies, batches 12 + 14) | long-term Treasury ETF | buy 4 (or 7) trading days before month end, sell at month end: t 3.8, 3.5-4.9%/yr while invested 14-28% of the time, -13..-15% worst drop vs -48% holding | small return; needs an ETF / bond-futures broker |
| 4 | Walk-forward max-Sharpe portfolio (AlgoVantages, batch 3) | QQQ/SPY/GLD/VNQ/TLT | 10.8%/yr like the S&P with a -29% vs -52% worst drop | needs an ETF broker |
| 5 | 90/10 stocks / short bonds (GeneZ Finance, batch 2) | ETFs | about index return with a smaller drop | it is basically index investing |

Combined check (user asked): #1 and #2 together correlate +0.74 month to month, so running both is about the same as one
rule at double risk. At 1% risk per trade: #1 37.9%/yr, -18% worst drop; #2 41.8%/yr, -25% (2016-26, leaning on 2017).

## Closest misses (watch list, not proven)
- **Noise-area intraday breakout** (Zarattini) - Nasdaq only, t 3.0, weakens with double spread.
- **Larry Williams volatility breakout** - Nasdaq 2022-26 t 2.7, every year positive, but flat on 2016-22 hourly data.
- **TQQQ volatility switch** - beats holding the Nasdaq since 1999, but still a -77% drop (2008) and worse than QQQ since 2010.
- **ADX > 50 trend swing on Bitcoin** - +1.3R per trade, t 2.0, front-loaded.
- **Rayner Teo Bollinger 200/4 on S&P 500 stocks** - 24%/yr with a smaller drop than holding the same stocks, but a lower
  Sharpe and a survivorship-biased universe.
- **Presidential election cycle** (batch 30) - S&P 1928-2026 t 2.5, best of 48 windows, but lags SPY holding since 1993.
- **Russell 2000 June rebalance window** - +1.4% per window, beats 99% of random windows, only 27 years (t 2.8).

## Works, but repeats what you already have
S&P short-dip buying keeps showing up and keeps working on SPY/QQQ: QS pullback, Volume RSI (t 4.5), Turnaround Tuesday
(t 5.2), "3 down closes". They are all the same family as the proven S&P RSI(2) dip-buyer already in WHAT_WORKS (2A).

## What reliably fails (so you can skip these videos)
- **Indicator combo scalps and day trades** on 1-15 minute charts: EMA/MACD/RSI/StochRSI/Ichimoku/Alligator/Parabolic SAR/
  Heikin Ashi/SuperTrend/TTM squeeze. After the spread they lose on almost every market; on 1-minute FX the spread is often
  bigger than the whole stop.
- **"90%+ win rate" claims**: high win rates came from tiny targets and wide stops; every one lost money after costs.
- **Smart-money / ICT / order blocks / FVG / liquidity sweeps** and other false-breakout fades (Turtle Soup, Wyckoff spring,
  swing failure) - fail everywhere, often looking good only on hand-picked or daily-bar replays.
- **Calendar effects** (turn of month, Santa rally, OPEX, holidays) - mostly normal market drift once compared with random windows.
- **Optimised settings** (e.g. BTC SMA 2/116) - neighbouring settings fall apart.
- Many honest testers reached the same answers on their own (London breakout, gap fade, TJR/ICT, MACD + 200 EMA, crypto dip rules).

## Suggested next steps (information, not financial advice)
1. **Forward-test one crypto breakout rule on the XM demo** (rule #2 Keltner is the simpler one; ETH fits a small account,
   BTC needs ~$840 at 2% risk). Run it for a few months before trusting it - 2025-26 results are much weaker than earlier years.
2. Keep the proven S&P RSI(2) dip-buyer as the core trading strategy; the hunt found nothing better for the S&P.
3. For long-term wealth (S&P goal): the max-Sharpe or 90/10 portfolios, with the TLT month-end rule as a small,
   uncorrelated add-on, all need an ETF broker rather than XM.

Files: plans and results per batch in `results/yt_hunt/batchN_PLAN.md` / `batchN_results.txt` / `batchN_robust.txt`,
code in `tools/yt_batchN_test.py`, combo in `tools/yt_crypto_combo.py`, summary of all results in `results/WHAT_WORKS.md`.
