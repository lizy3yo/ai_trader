# Round 136 plan (written 2026-12-25, before any result of this round): a looser entry candle for the 20/50 pullback

User: "it doesnt need to be engulfing remember it can just be a green candle or a close above or below". Round 134's gold 15m candidate used engulfing + close beyond the last candle.
Same setup (20/50 zone, body pullback, 4h 200 trend, stop 1 ATR beyond the entry candle, 5R, $33), the candle right after the pullback candle (mirror for sells):
GREEN = any green candle; LINE = green and closes back above the 20 line; CLOSE = green and closes above the red candle's high; ENG = green and covers the red body; BOTH = ENG + CLOSE (now).
Gold 5m, 15m, 1h, with and without the two checks (London / New York hours, 4h 20 over 50), also 3R; then BTC and ETH on 15m. BOTH with checks on 15m must give 165 trades.
**A looser entry replaces BOTH only if** on gold 15m with the checks it makes more a month in total, makes money in all three periods, and its worst drop is not over 1.5x ($516). Random entries as good are shown. Five versions, picked after seeing the data: no proof, only the better demo choice.

## Result (2026-12-25, `results.txt`; random entries were not run in this round)
Gold 15m with the two checks, 5R, $33: 
| Entry candle | Trades | Wins | $ a month (2017-22 / 2023-24 / 2025-26) | Average | Drop | Years up |
|---|---|---|---|---|---|---|
| GREEN | 470 | 21% | 26 / -17 / 67 | 25.6 | $1,156 | 8 |
| LINE | 345 | 22% | 28 / 6 / 59 | 29.2 | $697 | 8 |
| **CLOSE** | 169 | 28% | 29 / 26 / 35 | **29.6** | $377 | 10 |
| ENG | 244 | 23% | 31 / 7 / 17 | 23.7 | $516 | 7 |
| BOTH (round 134) | 165 | 28% | 30 / 28 / 27 | 29.2 | $344 | 10 |
- **CLOSE meets the rule and may replace BOTH: engulfing is not needed.** The two are almost the same trades (only 7 more signals), so it is a simpler rule, not a better one. What matters is the close beyond the last candle's high / low.
- GREEN adds 655 signals worth $0.8 each and loses in 2023-24. LINE earns the same with twice the trades and twice the drop.
- 5m loses with every entry candle; 1h with the checks is about zero with every one; BTC / ETH 15m weak with every one.
- Next is round 137. `bot/strategies/ema_zone.py` + `config_team_gold_2050.yaml` are an unfinished, unchecked bot (the user was only asking why; waiting for their yes); its gap_atr must be 0.05 as in the test.
**Small account at a fixed 0.01 lot (user's question, `small.txt`):** the stop was $2-6 in 2017-24, about $16 in the last 13 months (up to $30). Two years (34 trades) at today's stop sizes, blown = the next trade's stop + margin no longer fit (1:100 / 1:500 leverage): $100 45 / 30%, $200 11 / 7%, $300 2 / 1%, $500 0%. At the real prices of each January start since 2017 $100 survived (lowest $62), but a start right after the 2025-11 winner lost $79 in five trades.
**Shorter window, closes 03:00 to before 10:00 New York (4pm-10:45pm Manila), CLOSE entry (`early.txt`):** 152 trades, 29% wins, $31 / 23 / 31 (avg $29.6) a month at $33, drop $304. At 0.01 lot and today's stops $15.9 a month (long window $16.2), drop $123 (134), 2023 -$9. $100 at 1:100 stuck in 2 of 10 years (3 of 10), $300 in none. Same money with less screen time.
**1m (user: "what about 1m?", planned 2026-12-25 before the result):** same rules and checks on 1-minute gold bars, CLOSE and GREEN entries, 5R and 3R, with and without the checks, plus the spread as a share of the stop next to 5m / 15m / 1h, and the same trades with no spread at all. Tool `results/round136/one_minute.py`.
Result (`one_minute.txt`): 1m loses. With checks, 5R, CLOSE: 2,357 trades (20 a month), 14% wins, -$97 a month, drop $11,866, 2 of 10 years up; GREEN -$239; without checks -$461. With no spread at all CLOSE is $0.6 a month, so there is no edge before costs either. Spread as a share of the stop: 1m 18%, 5m 9%, 15m 5%, 1h 3%.
**Charts next to 15m (user: "so 15m is really the sweetspot?", planned 2026-12-25 before the result):** same rules (CLOSE, both checks, 5R and 3R) on 10m, 12m, 20m and 30m gold. A real effect should also make money on most of them, at least in part; if only 15m does, it is more likely luck. Tool `results/round136/near.py`.
Result (`near.txt`), checks, 5R, $ a month: 10m 10.0, 12m 20.5, **15m 29.6**, 20m 4.4, 30m 5.3 (1m -97, 5m -25, 1h 2). All four neighbours are positive over the whole period (same at 3R), with the peak at 15m, so not one lone chart; but each is weak (t 0.6-2.0) and all four lost in 2023-24. The 15m figure is probably flattered; the neighbours suggest nearer $10-20 a month at $33.
**Win rate against money (user: YouTubers say 50%+ is ideal; run after the other results, `winrate.txt`), 15m, both checks, at $33:** target 0.5R 64% wins -$1.8 a month, 1R 48% -$1.6, 1.5R 43% $3.2, 2R 40% $9.1, 3R 33% $15.9, 4R 30% $23.4, **5R 28% $29.6**, 6R 23% $27.2, 8R 20% $28.1. The closer the target, the more wins and the less money.
**20/50 demo bot (user: "it can be a bot but a separate category", 2026-12-25):** `bot/strategies/ema_zone.py` + `config_zone_gold.yaml` (magic 620167, 2% risk, demo only), CLOSE entry, both checks, closes 03:00 to before 10:00 New York. `tools/zone_check.py` against this research (same hours): all 152 trades on the same candle and side, 2 with another result (stop and target inside one 15m candle, or a gap), 1 extra; $3,484 against $3,518. Live-size window (12,050 candles): 40 of the last 40 signals the same. Dashboard set "20/50 Gold", may run beside another set. Trade by hand page, 15m tab: new rule and hours (`results/round136/page.py`): 152 trades, 29%, 9 of 10 years up (2023 -$2,003 at $750), $100K 2 Step passed 50 to 62%, none failed. Not started.
