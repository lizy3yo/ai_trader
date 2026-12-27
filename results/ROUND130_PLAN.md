# Round 130 plan (written 2026-12-24, before any result of this round): the 20/50 crossover strategy, month by month and on a $100K prop account

User (after the month tables of the breakout setups): "no what i meant was the crossover one where we have this". Rules fixed in rounds 122 / 123; both are known not to pass (WATCH at best). Nothing new is searched here.
- **P** = the user's 20/50 pullback, 1h, buys and sells: 4h close on the right side of the 4h 200 EMA; 20 / 50 crossover; pullback candle's body in the zone, never beyond the 50; next candle engulfs it and closes beyond its high / low; stop 1 ATR(14) beyond
  the entry candle; 30-day cap; out when the 4h trend breaks. Gold: target 5R (the best fixed target seen). BTC, ETH: no target. Also with a 2R target on all, the user's simple version.
- **C** = 50 / 200 crossover on 1h, BTC and ETH, close beyond the last candle's high / low within 5 candles, 2 ATR stop, at most 30 days.
Each also "awake": entries only when the candle closes 6am-midnight Manila (the user trades by hand).
Shown: $33 a trade by period, wins, losing run, worst drop; months. GFT 2 Step $100K, engine of round 127, gold 0.25 / 0.5 / 0.75%, crypto 0.05 / 0.1 / 0.15 / 0.2 / 0.25%; pick on 2017-22 starts = most paid in the first 24 months with failed and
lost <= 5%, read on 2023-24; compared with the breakout setups ($5,084 / $9,969). Must equal round 123's totals (gold 5R $1,182, crypto HOLD $13,897) and round 122's ($226 / 184 / 115 a month). Tool `tools/round130.py`.

## Result (2026-12-24, `results/round130/results.txt`, `months.txt`): the crossover strategies do not work on a prop account; the breakout setups stay the by-hand choice
- Totals equal rounds 122 / 123: gold 5R $1,182, crypto HOLD $13,898, 50/200 $226 / 184 / 115 a month, worst drop $1,357.
- **P (20/50 pullback) at $33:** 492 trades, $15,080, $91 / 213 / 147 a month, 15% wins, 30 losses in a row, worst drop $2,043, the best 5 trades are 72% of all profit. Buys $11,586, sells $3,493. Awake only $82 / 181 / 135. With a 2R target on all: $28 / -6 / -1.
- **$100K 2 Step:** P pick (gold $500, crypto $100): passed 33 / 4% within 24 months, paid $702 / $0 in the first 24 months, funded $216 / $288 a month; at $750 / $250 99 / 83% of the exams fail (day limit, big open profits given back). C (50/200): only $50 a trade
  stays within the limits, 3 / 0% passed; $100-300 fails 26-67% early. Breakout setups on the same test: $5,084 / $9,969.
- At $750 gold / $250 crypto without firm limits: total $126,258, average $1,061 a month, middle month -$767, 47 up / 70 down of 119, best Feb 2023 +$34,983, worst Sep 2023 -$3,435, worst year 2022 -$13,890, worst drop $20,894, best 3 months 67% of all profit.
- The user's screenshot (two falling lines, green body between them, then a big red candle closing below it) fits rule P as a sell, if the lines are the 20 and 50 EMA, price is below the 4h 200 EMA and the candle has closed. It was not a trade of the breakout setups.
- On the dashboard since 2026-12-24: page "Trade by hand" (`dashboard/static/byhand.js`, `byhand.css`, `byhand.json`), crossover and breakout side by side. Data: `results/round130/months.py`, then `tools/dashboard_byhand.py`.

## Follow-up (2026-12-24, user: "why 1h only, wheres the 5m 15m", written before its result)
Rule P unchanged (4h 200 EMA trend, gold 5R, crypto no target) with the entry on 5m, 15m, 30m as well as 1h; same risk ($750 / $250), same exam grid. Expected from round 123: worse than 1h. `results/round130/frames.py`.
Result (`frames.txt`), at $750 / $250: **1h stays the best size.** 5m: 3,636 trades, 8% wins, 84 losses in a row, -$24,627, worst drop $251,662. 15m: 1,535 trades, 10% wins, +$35,202 (average $296, middle month -$1,428), drop $59,129. 30m: 825 trades, 12% wins, +$121,958, drop $54,610.
1h: +$126,258, drop $20,894. $100K exams passed: 0 / 0%, 3 / 0%, 8 / 0%, 1 / 12%; no risk on 5m, 15m or 30m kept early failures <= 5%. Gold alone on 15m was positive in all three periods ($19 / 15 / 21 a month at $33, +$41,262 at $750), the only size besides 1h; seen after the fact, one of 12 market and size pairs.
Why (`why.txt`): spread as a share of the stop: gold 8.8 / 5.5 / 3.7 / 2.4%, BTC 18 / 11 / 7 / 5%, ETH 41 / 24 / 17 / 12% (5m / 15m / 30m / 1h). Gold 5m loses even without any spread (-$25 a trade at $750). All four sizes are on the dashboard page.
