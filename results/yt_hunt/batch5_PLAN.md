# Hunt batch 5 plan (2026-11-26), written before testing

Costs: XM Standard on XM markets (spread + swaps); ETFs 5 bp per side. Pass bars unchanged
(trading: t >= 3, beats coin by 0.02R, > half of markets positive, both halves positive; robustness checks only for passes).

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | Turtle Soup (afMPvP0YBp4, Strange Labs) | daily: today's low breaks the prior 20-day low that is >= 4 sessions old; buy stop at that low + 0.05 ATR fills the same day if the high gets back there; stop 0.01 ATR under today's low (mirror short). Exits: (a) close after 2 sessions, (b) 3R target max 5 sessions; phase 2: 10-day lookback, no age rule, (c) exit after 10 sessions, (d) half at day 10, half at day 20 (video's winner). Fill-day assumption: the low comes before the reversal (the stop cannot be hit on the fill day; optimistic, noted) | US100 D1 (video market) + 10 markets D1, full history |
| 2 | Laguerre RSI pullback (rIUgbCxHVB0, Trading Tact) | LRSI (Ehlers, gamma 0.8) crosses above 0.15, close > EMA50, signal bar 10:00-18:00 server (03-10 NY) -> long next open; stop 120 pips on AUDUSD (= the same multiple of median H1 ATR elsewhere); exit after 80 bars. Variant with mirror shorts | AUDUSD H1 (video market) + 10 markets H1 |
| 3 | WAE + Kijun + SSL (iOyz01BAGXE, Trade Pro) | defaults (none given): SSL(10) flips up, close > Kijun(26), Waddah Attar trend-up bar ((EMA20-EMA40) change x 150) > explosion line (BB 20/2 width) -> long next open (mirror short); stop 1.5 ATR, half off at 1 ATR, stop to entry, rest exits on the opposite SSL flip | 7 FX + GOLD, BTC, US500, US100 H4 |
| 4 | Connors RSI reversal (JZXDocEovZ8, Trading Tact) | CRSI(3,2,100) < 10 on this bar and the previous one, close below the lowest low of the 50 bars before -> buy limit at this bar's low valid 3 bars; target = stop = 60 pips on USDCAD (same multiple of median M15 ATR elsewhere). Mirror short (> 90, above 50-bar high) | USDCAD M15 (video market) + 10 markets M15 |
| 5 | S&P 5-min momentum pullback (7uZTV7GBCGM, Profectus AI) | entries 09:45-13:59 NY: close > SMA50, SMA50 rising vs 3 bars before, close - close 12 bars before > k x close, signal candle red -> long next open; fixed stop / target 3 / 5 points and 30 / 50 points; flat 15:55 NY; max 3 trades a day. k ambiguous (video says 0.03 = 3%, impossible for 933 trades): k = 0.001, 0.002, 0.003 | US500 M5 (2025-06 -> 2026-11) and M15 (2022-08+); US100 same |
| 6 | TQQQ DCA (WzH_T2Hbvp8, Henrique Wealth Academy) | $1,000 + $150 on the first trading day of each month. A: hold TQQQ while close > SMA200 (own), else cash; new money only while above. B: cash piles up; whenever TQQQ closes below its SMA200 all cash buys TQQQ; never sell. Benchmarks: plain monthly DCA into TQQQ, QQQ, SPY. Judge: final wealth and worst drop of the whole account | 2010-02 -> 2026-11 |
| 7 | Bollinger mean reversion with 4h trend filter (c9-SIpy3dEw, Quant Tactics) | 1h: close < lower BB(20, 2), last closed 4h RSI(14) > 55, ADX(14) > 20 on 1h and > 25 on 4h -> long next open (mirror: close > upper band, 4h RSI < 45); stop signal close -+ 4.5 ATR(14); exit next open after a close beyond the opposite band | BTC + ETH H1 (NEAR not in the data) + 9 other markets H1 |
| - | pUDUzcNA0l8 | duplicate: zones / structure / discount price action (SMC family); the video's own test: 0 of 12 versions profitable | - |
| - | NETFG-BtfTY | not testable: paid system, rules not shown | - |
| - | MlhX863op1Y | not testable: no market, setup, stop or target defined | - |

## Robustness checks (written after the first run, before running them)

Turtle Soup passed on 11 markets, but the daily test assumed the fill happens after the break and that the stop cannot be hit on the fill day.
On a daily bar the high could have come BEFORE the low (then the buy stop never fills). Checks:
1. Rebuild every daily bar from hourly bars (server day) and walk each fill day hour by hour: the order arms only after the
   break, fills when price gets back to the level, stop = day low so far - 1 tick, and the rest of the day can stop it out.
   This is the decisive check; the result must still pass the trading bar.
2. On the hourly-resolved version: spread x2, entry offset 0.2 ATR instead of 0.05, longs only / shorts only, 2016+ only,
   trades grouped by day (t on daily sums), US100 and US500 alone, random entries on break days (coin already in the table).
