# Round 165 plan (written 2027-01-01, before any result): 8/13/21 cross, out after seconds or minutes (gold)

User, with two MT5 history screenshots (deposit $10, balance $266.59, XAUUSDm, 31 Dec 2026): "no you dont have to be 1:2 ... its like taking a trade in like a seconds minutes, as you can see the pattern?"
**Read from the screenshots:** 15 trades of 0.05 (one 0.02) readable, in 5 groups of 2 to 4 closed in the same second; entries within $0.10 to $1.06 of each other; gold moves of $0.29 to $3.56, middle about $1.25; buys and sells; no losing trade shown. Not shown: opening times, stops, the older trades, open positions.
Signals: A = 8 crosses 13, B = 8/13/21 in order (round 164), on 1m and 5m closed candles, 4h 200 EMA trend or none.
1. **Ticks** (real XM bid / ask, 2026-06-29 to 2026-11-12), 0.05 lot, one trade at a time: out after 30 s, 1, 3, 5, 15 minutes; or target $0.5, 1, 1.5, 2.5, 3.5 with the same stop, 3x the stop, or no stop (closed after 5 days at the latest). 8 x 20 = 160 versions, at XM's real spread, at $0.20 (cheap broker) and at zero.
2. **Long history** (1-minute prices 2015 on): the same signals, out after 1, 3, 5, 15 minutes: 32 versions.
3. **The account:** $10 to $266.59 or broke, started at every signal, groups of 3 at once or adding up to 4 when it goes against, all closed at $1.50 average profit, no stop. Lots fixed 0.05 each, or growing with the balance. No margin limit (at 1:100, 0.05 lot needs about $179). A coin flip without costs gets there 10 / 266.59 = 3.8% of the time.
**Pass:** money at XM's spread on the ticks AND in 2017-22, 2023-24, 2025-26 on the long history, t above the best of a luck search. Cheap-broker results are shown, not a pass.

## Result (2027-01-01; `results/round165/ticks.csv`, `account.csv`, `history.csv`)
**FAILED.** 0.05 lot, gold.
- **Ticks at XM's spread ($0.55 middle): 1 of 160 versions up** (B 5m, +$1, no stop: +$20 with one -$1,131 trade). Cheap broker $0.20: 10 of 160, best t 1.1. Zero spread: 31 of 160. Before costs a quick trade makes about nothing; the spread takes about $2.75.
- **Win rate misleads:** A 1m, 4h trend, +$1, no stop: 730 trades, 719 won (longest run 151), total -$4,084; one loss up to -$1,484.
- **Long history, out after 1 to 15 minutes: 0 of 32**, every period negative. A 5m out after 5 min -$35,713, after 15 min -$32,297; A 1m after 5 min -$178,300 since 2017.
- **$10 to $266.59 in groups of 3 or adding, no stop:** at XM's spread 0 to 2.5% of 200 starts get there per version, the rest go broke; zero spread 0 to 5.5%, about the coin-flip 3.8%. Starts overlap.
- What the screenshot trader entered on is not known: opening times and stops are not shown.
