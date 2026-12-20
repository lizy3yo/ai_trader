# Hunt batch 34 plan (2026-11-29), written before testing - search rounds 10-12 (gold, US indices, FX + crypto;
registry 66,355; 107 transcribed and screened in s081-s089): 3 new rules.

Costs: XM spread = max(recorded bar spread, today's typical spread scaled by price: BTC 4,000 pts at $75,930, ETH from
its econ file); XM swap every night (BTC long -3,220 pts/day at $75,930, scaled by price; ETH from its econ file).
Periods: BUILD 2017-22, CHECK 2023-24, EXAM 2025-26. R = profit / the rule's own stop (or 2 x ATR20 where the rule has no
stop), so 1R = $10 at 2% of $500.

## fGj-kcVqMH8 - WaveTrend oversold cross-up (BTC 4h; video: 44 trades, 41% win, +108%)
WaveTrend (LazyBear defaults: channel 10, average 21; wt2 = SMA4 of wt1). Buy at the next 4h open when wt1 crosses above
wt2 while wt1 < -53. Stop 2.6% below entry, target 8% above, longs only. Markets: BTC (video), ETH.
Control: random long entries on the same market and years with the same stop / target (200 draws).

## wu2Ua1WczGU - BTC daily SMA50 + EMA7 + RSI(2) > ADX(2) (video: 2012-now, PF 2.86, gross)
Long at the next daily open when close > SMA(50), close > EMA(7) and RSI(2) > ADX(2) (Wilder); exit at the next open after
RSI(2) < ADX(2). No stop in the video: R per 2 x ATR(20) at entry, disaster stop 3 x ATR(20). Markets: BTC (video), ETH.
Control: random long entries with the same holding times (200 draws) - BTC rose ~100x, so holding long must be beaten.

## CUMGS63FbqY - Schaff Trend Cycle + EMA200 scalp (5-minute; video: "70% win rate", no numbers)
STC (TradingView defaults: MACD 23/50, cycle 10, factor 0.5). Long when STC crosses above 25 and close > EMA(200); short when
it crosses below 75 and close < EMA(200). Entry next 5-min open; stop beyond the lowest low / highest high of the last 10
bars; target 1.5 x the stop; flat 16:55 NY. Standard universe (7 FX majors + GOLD + BTC + US500 + US100), `scalp_search.load`.

## Pass (hunt bar, fixed now)
Crypto rules: on the video's market per-day t >= 3 over 2017-26, average > 0 in BUILD, CHECK and EXAM, beats the control
by >= 0.05R, and ETH average > 0. Scalp: pooled per-day t >= 3 in BUILD, average >= +0.05R, CHECK > 0, and at least 6 of
11 markets positive in BUILD. Tool: `tools/yt_batch34_test.py` -> `results/yt_hunt/batch34_results.txt`.

## Result (2026-11-29, `results/yt_hunt/batch34_results.txt`): 0 of 3 pass
- WaveTrend cross-up (BTC/ETH 4h, 2.6% / 8%): BTC -$0.52 a trade (t -0.4), ETH -$2.10; no better than random entries.
- SMA50 + EMA7 + RSI(2) > ADX(2) (daily): closest. BTC +$1.42 a trade vs random +$0.28, positive in BUILD / CHECK / EXAM
  (+$1.05 / +$2.72 / +$0.70), but per-day t 2.3 (< 3); ETH +$1.33 but 2023-24 -$0.38. Overlaps the BTC trend edge already
  traded by the crypto Keltner bot. Not adopted.
- Schaff Trend Cycle + EMA200 5-min scalp: -$1.83 a trade pooled over 90,040 trades (t -31.7), 1 of 14 markets up.

## Search round 13 (2026-11-29, code-level phrasing: Pine Script, TradingView, named indicators, Python backtests)
1,616 new videos, 59 promising titles, 31 transcribed and screened (s090-s092): 0 new rules (all duplicates of tested
families, mostly indicator crosses, WaveTrend, Hull/SuperTrend flips, dip buying). Rounds 10, 11 and 13 found nothing new;
round 12 found 3 (all failed). The YouTube hunt is saturated: about 68,000 videos registered, no untested family left in
the last 4 rounds that passes.
