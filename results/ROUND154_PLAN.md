# Round 154 plan (written 2026-12-25, before any result): a second gold setup to trade BY HAND next to the 20/50

User: "can you find me a strat then tho in gold we can trade by hand". They trade in Manila, trade the gold 15m 20/50, like simple rules and would like 50%+ wins.

## What is tried (gold, minutes from March 2015, today's XM costs, $750 a trade, decided only when a candle has closed, stop and target placed at once, one trade at a time, out after 30 days at the latest)
- 24 simple signals, each readable by eye or with one standard indicator, sells are the mirror: close above the high of the last 20 / 55 / 100 / 200 / 360 candles; above yesterday's high; above last week's high; Keltner push (24 EMA + 2 ATR);
  big candle (body over 1.5 ATR, closes near its high); inside-bar break; squeeze break; retest of a 55-candle breakout; touch of the 20 EMA; touch of the 50 EMA; 20/50 cross; MACD cross; SuperTrend flip; dip with RSI(2) under 10; RSI(14) back over 30; three red then a green;
  lower Bollinger band and back inside; hammer at a 20-candle low; swept 20-candle low; three strong green candles.
- Charts 30m, 1h, 4h. Entry hours: the 20/50 hours (New York 3 to before 10) or awake (6am to midnight Manila = New York 17 to 11).
- Trend: none, the user's 4h trend (200 EMA + 20/50), yesterday's close above the daily 50 EMA, price above the 1h 400 EMA. Buys + sells, or buys only.
- Stop: 1 ATR past the signal candle, 2 ATR, 3 ATR. Target 1 / 1.5 / 2 / 2.5 / 3 / 5 times the risk.
## Pass
100+ trades; up in 2015-22, 2023-24 and 2025-26; $5+ a month per $100 of worst drop; then: more such versions than luck gives (random signs per week, same for all versions, 120 worlds); neighbours (next chart, stop, target) mostly up; beats 90% of random entries in the same hours, trend, side and year;
1.5x spread; and together with the 20/50 more money per $ of worst drop than the 20/50 alone (10.2). Marked separately: 50%+ wins and 40%+ wins.
Honest choice: best 20 versions of 2015-22, then what they made in 2023-26. Controls: the gold breakout already on the Trade by hand page (360 candles, 1h, 400 EMA, 2 ATR, 2.5R, buys) must make money as before. Second calculation of the winner with own code.

## Tougher checks (written after the main table, before these were run)
Main candidate, chosen for the user's wish (about 50% wins, simple, passes the money limits on both targets): gold 1h, 20 EMA crosses the 50 EMA with the user's 4h trend (200 EMA + 20/50), awake hours, buys and sells, 3 ATR stop, target 1.5R (239 trades, 52%, $49,175, drop $6,967) or 2R (231, 46%, $62,297, $7,714).
A. Neighbours: EMA pairs around 20/50, stops 2 to 4 ATR, targets 1 to 3R, charts 30m / 45m / 1h / 90m / 2h, trend parts one by one: at least 60% up in all three periods. B. Random 1h candles, same trend, side, year, hours: beats 90%. C. 1.5x and 2x spread. D. Without the 5 best trades still up. E. Other markets (information).
F. With the 20/50 pullback: more money per $ of drop than 10.2 alone. G. Own-code second calculation.

## Result (2026-12-25; `results/round154/read.txt`, `cross.txt`, `check.txt`, `final.txt`, `luck.txt`)
18,957 versions, 60% make money (gold rose), 31 pass the money limits; luck gives 21 on average (middle 10), as many in 22% of worlds. Honest choice: the 20 best of 2015-22 ($49,488) made $17,007 in 2023-26, 85% up.
- **CANDIDATE, by hand: gold 1h, the 20 EMA crosses the 50 EMA with the user's 4h trend, awake hours (6am to midnight Manila), 3 ATR stop, buys and sells.** Target 1.5R: 239 trades, **52% wins**, $49,175 ($349 a month), drop $6,967, 6 losses in a row, 11 of 12 years up ($28,977 / 9,697 / 10,500). Target 2R: 231, 46%, $62,297 ($442), $7,714, 11 of 12 ($34,713 / 12,622 / 14,962).
- A pass: 49 of 67 neighbours up in all three periods, 66 of 67 make money. B pass: beats 2,000 random picks (99.9 to 100%). C pass: 2x spread $45,909 / $59,160. D pass: without the 5 best $43,025 / $54,604. G pass: own code 269 of 269 entries, 269 and 268 the same winner or loser.
- E: gold only. USDJPY $18,897 / $32,894 is up in all periods, BTC small, ETH, GBPUSD, US500 lose. The charts next to it are weaker (30m and 2h lose in 2023-24).
- F FAIL by a little: with the 20/50 pullback $152,712 / $165,834, drop $10,820 / $12,511, per $100 of drop 10.0 / 9.4 against 10.1 alone. More money, not better money per $ of drop. Monthly correlation 0.18 / 0.15, 45 trades open together with a 20/50 trade, never opposite.
- Luck over the whole search: a version as strong (t 3.67 / 3.39) turns up in 37% / 65% of random worlds -> not proven.
- By hand: up to 60 minutes late still $39,635 to $49,737 (1.5R), but the drop grows to $12,299. Only in the 20/50 hours (4pm to 10:45pm Manila): 126 trades, 52%, $25,812, drop $4,705, 11 of 12 years up.
- Dips lose on gold (RSI(2), RSI(14), lower band, swept lows); breakouts and crosses earn. The 360-candle breakout of the page: $19,650 to $46,043 with 3 ATR, drop about $9,700.
- Decision: CANDIDATE for demo / by hand small, 20/50 unchanged, nothing built. Next is round 155.

## Demo bot and page (2026-12-25, user: "add it in trade by hand and also have a bot into it also")
- Bot: `config_cross_gold.yaml` (GOLD H1, magic 620169, 2%, demo only), same strategy file with `entry: cross`, `use_trend_exit: false`; dashboard set "Crossover Gold". NOT started.
- `tools/cross_check.py`: bot 221 trades (52% wins, $46,362 at $750, drop $6,848) against research 222; 220 on the same candle, all the same side, 1 result apart by more than 0.3R; live-size history 0 of 349 different. The 20/50 Gold (154 trades) and 50 Line Bitcoin bots give the same trades as before.
- Hours, exact: 1h candles that close 6am to 11pm Manila (5am to 10pm in the US summer). Gold is shut from 6am to 7am (5am to 6am), so by hand it is 7:00 AM to 11:00 PM until Fri 2027-03-12, 6:00 AM to 10:00 PM from Mon 2027-03-15 to Fri 2027-11-05.
- **Small account:** 0.01 lot risked $33 to $111 (middle $52) in the last 12 months. At $1,650 and 2% the bot would have taken only 7 of 21 trades; 2.5%: 15; 3%: 17; at $3,000 and 2%: 20. Dashboard minimum $1,720.
- Beside the other gold bots at $33 a trade since December 2016 (`results/round154/overlap.txt`): crossover $16 a month (drop $301), Breakout Gold $21 ($417), 20/50 Gold $29 ($302), all three $66 ($622). Never on opposite sides; all three open at once 8 times in 10 years.
- Page: tab "20/50 crossover, gold 1h" (`results/round154/page.py` -> `tools/dashboard_byhand.py`), 4 trades, 2 skips, 4h chart, months for 1:1.5 and 1:2.
