# Round 24 test plan (2026-11-22), written BEFORE any full backtest

30 Trading Lab videos sent by the user, transcribed to `videos/*.txt`. Code: `tools/video_r24_test.py`
(per-trade rules), `tools/video_r24_extra.py` (yearly-return and stock-screen claims), helpers in
`tools/r24_lib.py`. Only smoke tests on 1–3 markets were run while coding; two bugs found that way were
fixed before this plan was frozen (see the bottom).

## Markets (standing universe)
EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, US500Cash, US100Cash.
Forex bars before 1999 are excluded (partly flat old data). The stock-screen video uses our 54 US stocks.

## Costs and fills (same as rounds 21–23)
Real spread (the recorded bar spread or today's XM spread, whichever is wider, scaled to price), real swaps,
longs buy at the ask, shorts sell at the bid. Signals decided on a bar's close fill at the next bar's open;
limit orders fill only when price reaches them, in fill-time order. Stop first if stop and target share a
bar; no target on the fill bar; exit signals act on the close and fill at the next open.
**A** = the video's own exits. **B** = usual exits (1.5 ATR stop, 2R target, EMA200 direction).
**Coin** = random side with the same entry bar, stop distance and exit bar.

## Rules (number = video)
| # | Video | Rule as coded | Charts |
|---|---|---|---|
| 01 | If Your Chart Does This… BUY | 3 lower lows with shrinking drops + RSI(14) divergence at the last low; enter when price closes above EMA50, the daily pivot AND the last resistance; stop below the low − 1 ATR (channel rule); exit when price closes below both EMA50 and pivot | M15–D1 |
| 02 | Best Finviz Screener Settings | technical parts of 3 presets on 54 US stocks (oversold bounce, 50-day-high breakout, MA bounce); usual exits; random-entry twin. Fundamentals/float untestable | D1 stocks |
| 03 | Where to Set Your Stop Loss | same entries (EMA20 cross in EMA200 trend); stop at the swing low vs swing low − 1 ATR; 2R target and fixed-price target; stop-out rate on identical entries | M15–D1 |
| 04 | Warren Buffett How To Invest | monthly index buying vs "wait in cash while overvalued" (proxy: > 5%/10% above the 200-day) | US500 |
| 05 | DEMA SuperTrend | DEMA(200) + SuperTrend(12, 3) flip (or price crossing the DEMA while SuperTrend agrees); stop at the SuperTrend line; exit on the opposite flip. Variant: exit at the Fibonacci-Bollinger 1.0 band | M15–H4 |
| 06 | CRAZY RSI Scalping | Chandelier Exit(1, 2.3) buy signal + RSI(25) crossed above its SMA(150) (within 5 bars) + above EMA200; stop at the recent swing low; 25% off at 1R/1.5R/2R/3R. "BJ SuperScript" is a closed script and is left out | M5–H1 |
| 07 | 4 BEST Confirmation Indicators | base SuperTrend(10,3) and EMA50/200 cross, each alone vs + Donchian Trend Ribbon (all 10 green) vs + all-green MA/RSI/MACD/pivot panel (FMUS-style). Trend Meter / "hakult" are closed scripts | M15–D1 |
| 08 | I Tested The MACD | daily MACD histogram long-only / short-only vs buy-and-hold; top/bottom-5% histogram extremes → next 10 days; the "best settings" 2/60/2 daily and 30/57/27 weekly on the S&P, split before/after 2019 | D1 |
| 09 | ULTIMATE Fibonacci Guide | leg ≥ 3 ATR; pullback touches 23.6/50/61.8/78.6 and closes back, next candle confirms; stop level − 1 ATR; half at the swing high, stop to entry, rest at 161.8% | M15–D1 |
| 10 | Double Your Account in 30 Days | SSL(20) cross + Chaikin Money Flow > 0 + Volatility Oscillator spike; stop at the swing low; exit on the opposite SSL cross. Variant + EMA200 (video tip) | M15–H4 |
| 11 | ONLY Candlestick Guide | engulfing, multiple wicks, doji + 2 confirmers, hammer, tweezer at 2-touch support/resistance; momentum candle out of a range; marubozu. Stop beyond the pattern − 1 ATR, 2R | M15–D1 |
| 12 | Secret Formula S/R | H1 2-touch zones; on M5/M15, after tagging a zone, a close through the last minor swing AND EMA20 AND the daily pivot; stop beyond the tag extreme; target the next H1 level | M5, M15 |
| 13 | AMAZING Entries | downtrend + break of structure; limit at the middle of the supply candle before the break; stop above it; target the leg low | H1–D1 |
| 14 | Most Powerful Strategy | false breakout of a swing level, then two lower lows; limit at the middle of the highest FVG of the second leg; stop at the fakeout high; target where the move started | M15–H4 |
| 15 | How Hedge Funds Manipulate | big tick volume on a small candle → long (no exits given → 1.5 ATR / 2R); strict and loose versions | M15–D1 |
| 16 | Triangle Pattern | converging pivot lines, close through a line before the apex; target = pattern height; stop = the opposite line (not given) | H1–D1 |
| 17 | I Tested Divergences | close at an N-day low while RSI is not (N = 2/5/10, RSI 2 and 14), long only; exit close > prior day's high or 10 days (video: "mean reversion", undefined); 3 ATR disaster stop | D1 |
| 18 | Profited 1040% | leg ≥ 4 ATR; pullback into 0.5–0.618 without passing 0.618; retest of 0.382–0 without a new high; limit at 0.88 (and 0.886); stop below the leg low; target the leg high | M30–H4 |
| 19 | Reversal Strategy | liquidity grab of a pivot low (trade through, close back); a close above the grab candle's high within 3 bars; stop below the grab; target the recent high | M15–D1 |
| 20 | Copy Hedge Funds (order blocks) | last opposite candle before an aggressive move that breaks structure; first touch; confirmation candle closes back; stop beyond the block; target the move's extreme | M15–H4 |
| 21 | ULTIMATE Supply Demand | same zone; limit at the zone edge on the first return; variant: only zones with a fair value gap | M15–D1 |
| 22 | Beginner Ep.4 | long lower wick → up, long upper wick → down (no level), 1.5 ATR / 2R | M15–D1 |
| 23 | PERFECT Entries (Fibonacci) | Williams fractals(10) leg ≥ 4 ATR; limit at 0.382, stop below 0.618; target the high; variant + 200 EMA | H1, H4 |
| 24 | Made Him 1.1 Million (Larry Williams) | Donchian(96) touch + Large Trade Index(25, 20) green + volume > 30-bar average on a green bar; stop below the middle line (swing low if > 3 ATR away); 2R | M5 (video), M15 |
| 25 | Made Him 153 Million (BNF) | ≥ 20% (35%) below the 25-bar average + RSI < 30, then the MACD histogram turns up; stop below the 5-bar low; target the 25-bar average. Trading markets (H4, D1) and 54 US stocks (D1) | H4, D1 |
| 26 | $70,536 in 60 Days | 09:30–11:00 ET sweep of the previous day's high/low, then a market-structure shift with a fair value gap; limit at the gap's centre; stop beyond the sweep; target the opposite level; flat at day end (M1 step done on M5) | M5 |
| 27 | Made Him 82 Million (Kullamägi) | 54 US stocks: ≥ 30% rise in 3 months, 10–40 day tight base around the 10/20 SMAs, buy the break of the base high; stop at that day's low; ⅓ off after day 5, stop to entry; rest out on a close below the 20 SMA | D1 stocks |
| 28 | UPGRADED Heiken Ashi | smoothed HA (10/10): 5+ candles one colour, flip, pullback into the HA body, a candle closes the new way → enter; stop at the pullback low; half at 1.5R, stop to entry, rest out on the HA flip | M15–D1 |
| 29 | This Indicator Predicts The Future | most-correlated past 20-bar window (searched only in the previous 5,000 bars) projects the next 20 bars; + SSL Hybrid McGinley(200) colour + volume oscillator > 0; stop recent swing low, target recent swing high; skip if the projection hits the stop first | M15–H4 |
| — | How To Find Stocks To Day Trade | low float + news catalysts: no float/news data → not testable | — |

## Pass rules (unchanged)
Luck score (t) ≥ 3 over all markets together, clearly better than the coin, profitable in most markets
and in both halves of the data. A pass gets the one-try final exam on hidden recent data, the lot-size
check (`tools/lot_check.py`) and a place on the report card.

## Bugs found in smoke tests (fixed before the full run)
- Order blocks (20): entries were allowed before the 5 bars that define the block had closed (look-ahead,
  showed 75% wins). Now entries start after the block is known.
- Volume rule (15): "50-bar volume high on a tiny candle" never happens → defined as volume ≥ 2× its
  20-bar average (plus a looser 1.5× / 0.8 ATR version).
