# Round 103 plan (written 2026-12-09, before any result of this round): did we miss a confluence?

The user: "based on the confluence check all the strategy also that we did maybe we miss something like the
confluence that why it didn't work". Rounds 99-102 tried only a few confluences (EMA200, higher-timeframe structure,
RSI 50, ADX 25, London+NY, S/R, candles). This round tags every trade of those rounds with ~20 confluences and searches
for any single confluence or pair of confluences that turns them profitable, against a luck baseline.

## Trades (one exit for all, so families compare: 2R target)
- R99 EMA crosses (style R: stop 1.5 ATR, 2R, both sides).
- R100 the user's trend / pullback entries (2R).
- R101 break of structure / higher low, no confluence (2R).
- R102 structure + Fib zones + candles, no confluence (2R).
Duplicates (same market, bar size, signal bar, side, family) are kept once. Bar sizes 15m / 1h / 4h / daily.
Groups FX / GOLD / CRYPTO; periods BUILD 2017-22, CHECK 2023-24, EXAM 2025-26; today's XM costs.

## Confluences (measured at the signal candle; "with" = agrees with the trade's side)
EMA200 side; EMA50 side; EMA50 slope (10 bars); distance from EMA200 (< 1 / 1-3 / > 3 ATR); RSI(14) side-adjusted
(< 40 / 40-60 / > 60); ADX(14) (< 20 / 20-30 / > 30); volatility regime (ATR vs its 200-bar median: < 0.8 / 0.8-1.25 /
> 1.25); session (Asia 19-03, London 03-08, overlap 08-12, NY afternoon 12-19, New York time; not on daily bars);
weekday; daily trend (yesterday's close vs daily EMA50); yesterday's candle direction; position vs yesterday's high /
low (beyond with / inside / beyond against); Bollinger(20, 2) %B side-adjusted (< 0.2 / 0.2-0.8 / > 0.8); signal
candle body / range (< 0.3 / 0.3-0.7 / > 0.7); stop size (< 1 / 1-2 / > 2 ATR); last 5 closes in the trade's
direction (0-1 / 2-3 / 4-5); spread / stop (< 5% / 5-15% / > 15%); weekly trend (last week's close vs weekly EMA20);
20-bar momentum (with / against); higher-timeframe structure (with / none / against).

## Search and pass mark
Every single confluence value and every pair of values from two different confluences, for each family (and all
families pooled) x group. Chosen on BUILD only: n >= 200 trades, average R > 0, monthly t >= 3. Then CHECK > 0, EXAM > 0,
and > 0 at 1.5 x spread in all three periods.
**Luck baseline:** the same search repeated 20 times with each trade given the confluences of another random trade
(same group). If the real search finds no more survivors than the shuffled ones, the confluences add nothing.
Also reported: how much each confluence value changes the average $ a trade (pooled, BUILD / CHECK / EXAM).
Tool: `tools/round103.py` -> `results/round103/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-09, `results/round103/results.txt`, `loose.txt`): NO missing confluence - the base trades have no edge
- 437,115 trades from rounds 99-102 (2R exit, duplicates removed), each tagged with 20 confluences.
- **Strict search (BUILD t >= 3, then CHECK / EXAM / 1.5 x spread > 0): 0 survivors** among ~3,000 singles + pairs in
  15 family x group scopes. Luck baseline: 0.1 on average.
- **Loose search (just positive in all three periods, no t test):** FX 0 (luck 0); crypto 0 (luck 0); gold 10 (luck
  1.9 on average, up to 9).
  The gold ones are all "momentum with you" on Thursday / Friday: last 4-5 closes in the trade's direction, beyond
  yesterday's high / low, RSI > 60. Best: Friday + last 5 closes with, +$2.66 / +$4.12 / +$4.65 a trade, t 1.3
  -> a faint hint, not a strategy.
- Single confluences ($ a trade, all trades B / C / E): FX -$5.63 / -$6.33 / -$6.35, and no confluence value gets
  above -$2. The best FX "confluence" is a wide stop vs the spread (spread < 5% of the stop: -$2.16 / -$1.26 / -$2.72),
  i.e. what loses is mostly the cost. Gold -$2.31 / -$1.82 / +$0.87; best is momentum with you (last 5 closes with:
  -$0.51 / +$0.20 / +$3.15). Crypto -$2.56 / -$5.59 / -$4.44; none positive in all three periods.
- Conclusion: a filter can only pick a subset of trades. These entries are about a coin flip before costs, so no
  subset holds up. The missing piece is not a confluence; it is an entry with a real edge.
Status: no confluence found. Live bots untouched. `results/round103/tagged.pkl` not for git.
