# Replication of passed rules on new XM markets (written 2026-11-27, before any result)

User: "try more, find more". Instead of new rules (curve-fitting risk), the rules that already passed are run UNCHANGED
on XM markets they never saw. A rule that works on a new market without tuning is real extra evidence and extra trades.
XM symbols found (read-only list): 60 cryptos, metals (SILVER, XPTUSD, XPDUSD, XAUEUR, XAUJPY), energies (OILCash,
BRENTCash, NGASCash), US2000Cash, ETF CFDs (TLT, GLD, SPY, ...). Data: MT5 bars (read-only export), XM costs and swaps.

## R1 - Crypto Keltner breakout (config_eth_keltner.yaml, unchanged) on every other XM crypto
4-hour bars; close crosses above EMA(24) + 2 x ATR(24) -> buy; exit after a close below EMA(24); backup stop 3 x ATR;
longs only. Coins with < 2 years of 4-hour history are skipped. Pass for the GROUP: pooled per-day luck score >= 3 and
more than half of the coins positive after costs. A coin joins the bot list only if it is positive in both halves of its
own history and has >= 30 trades.

## R2 - Gold trend breakout (config.yaml, unchanged) on SILVER, XPTUSD, XPDUSD, XAUEUR, XAUJPY, OILCash, BRENTCash, NGASCash
1-hour bars; break of the prior 360-hour high above EMA(400), longs, 09:00-23:00 server time; stop 3 x ATR, target 5 x ATR.
A market joins if: >= 60 trades, average >= +0.10R, luck score >= 2, both halves positive.

## R3 - US-index volatility breakout (config_nq_vbo.yaml rule, unchanged) on US2000Cash (Russell 2000)
Same join rule as VBO_EXPAND_PLAN.md (luck score >= 2, positive in BUILD, CHECK and EXAM, positive with the bot fill).

## R4 - TLT end-of-month long on XM's TLT CFD
Buy at the close 4 trading days before month end, sell at the month's last close (the hunt's pass, batch 12), with XM's
recorded spread and swap. Pass: average after costs > 0 with t >= 2 over the CFD's available history, and the same sign as
the ETF result over the same dates.

## Result (2026-11-27): nothing new joins - `results/replication.txt`
- R1 crypto Keltner on 51 other XM coins: GROUP FAILS (11 of 51 positive, pooled -0.83R, t -15.6). XM's spreads and swaps
  on small coins are huge vs their 4-hour moves (many coins -1R to -21R per trade). 8 coins clear the loose per-coin rule
  (BCH, BTG, DOGE, LINK, NEAR, SOL, XRP, ZEC), but with 51 tries about that many would by luck; only XRP has a luck score
  above 2 (+0.62R, t 2.3, 2017-26). Not added; XRP at most a watch item.
- R2 gold trend breakout on SILVER, platinum, palladium, XAUEUR, XAUJPY, oil, Brent, gas: none joins (best XAUEUR +0.10R
  t 1.0, silver +0.07R t 0.7).
- R3 US-index volatility breakout on US2000: +0.000 x risk, t 0.0 - nothing (the edge is US100 / US500 only).
- R4 TLT month-end on XM's TLT CFD: only 10 months of history (2026); -1.76% per trade vs -0.62% on the ETF the same
  months: the CFD's costs and swap eat about 1.1% per trade. Not viable on XM; keep it for a real ETF broker.
