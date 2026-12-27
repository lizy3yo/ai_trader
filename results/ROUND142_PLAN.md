# Round 142 plan (written 2026-12-25, before any result of this round): the user's 20/50 on all the gold data there is

User: "and why only 10 years tho??" -> "test it with all the datas available tho". All tests of the rule so far start in 2017 (the loader starts in June 2016). Gold files: 1-minute from 2014-12-31, 1-hour from May 2013, daily from June 2001.
Rules unchanged, nothing is tuned here. $33 a trade, today's spread as the floor (scaled by price), swaps, one trade at a time.
- **A. The real test:** exact 15m rule (closes 3-10 am New York, 5R) on March 2015 to December 2016 (the 4h 200 EMA needs two months first). Versions: BASE, BASE + F200 (15m 50 beyond its 200), LOOSE + F200. Also the same rule on 10m, 20m, 30m and 1h. Against random entries (same trend, side, hours, stop, target).
- **B. 1h chart, hourly file:** same rule on 1h candles, May 2013 to December 2016 (from about July 2013). The path inside an hour is unknown: the stop counts first. Checked against the 1-minute result on 2017-26. The 1h version is weak on 2017-26 (+$2 a month), so this says little about the 15m.
- **C. Daily chart:** the same idea one step up: close beyond the 200-day EMA, 20/50 cross, pullback, 5R, no hours, up to 3 years a trade. 2002 to 2016 and 2017 to 2026. A different strategy, only shows if the idea is general.
**Reading (fixed now):** only A counts. Money made and better than most random entries = a point for the edge. Money lost = a warning; how big depends on how often the 2017-26 trades, drawn at random, would lose over as many trades (shown). No filter or hour is changed because of the result.
Checks: with the longer data, 2017-26 must give the same 152 trades and money. Tool `tools/round142.py`.

## Result (2026-12-25; `results.txt`, `results higher spread.txt`)
**A point for the edge: the exact 15m rule made money on the two years it had never seen.** $33 a trade.
| March 2015 to Dec 2016 | Trades | Wins | Total | A month | Worst drop | Random entries as good |
|---|---|---|---|---|---|---|
| **BASE** | 30 | 37% | $1,159 (2015 $232, 2016 $927) | $52.7 | $201 | 1% |
| BASE + F200 | 26 | 35% | $892 (-$68, $960) | $40.5 | $169 | 2% |
| LOOSE + F200 | 117 | 25% | $1,845 ($667, $1,178) | $83.8 | $457 | 2% |
- **March 2015 to Nov 2026, BASE:** 182 trades, 30% wins, $4,676, $33.2 a month, drop $304, 11 of 12 calendar years up.
- **F200 did not help here:** over all years $4,463 with the same drop, against $4,676 without it. No reason to add it to the bot (takes back round 140's suggestion).
- **Neighbour charts 2015-16:** 10m $17 a month, 20m $26, 30m -$5, 1h $0.5. Their random entries were as good in 19%, 17%, 66%, 50%, so the neighbours do not add proof.
- **B, 1h hourly file:** July 2013 to Dec 2014 15 trades, -$303; 2015-16 -$23; 2017-26 -$215 (from minutes -$50). The 1h chart does not work.
- **C, daily chart:** the exact rule gives 12 trades in 24 years (+$416), too few to say anything.
- **Costs:** with each year's own recorded spread instead of today's level (floored at today's), BASE makes $952 in 2015-16 and $2,918 instead of $3,518 in 2017-26; all years $27.5 a month, drop $506, 11 losses in a row. Three 5R winners turn into losers over a few cents of spread, so a low spread matters.
- **Fault found and fixed:** the first run used that higher spread by mistake (the new loader skipped round 27's rule); the 2017-26 check caught it. After the fix 152 trades, $3,518, every price and exit the same.
- Still not proof: 30 trades, and the rule was picked on the later years. No older minute data here. Next is round 143.

**On the page (2026-12-25, user: "yes add them with number of trades also per month"):** `results/round142/page.py` -> `page.json` (same costs as the page before, 2017-26 months identical); the Trade by hand page shows March 2015 to Nov 2026 with trades per month on the gold 15m tab: average month +$734 at $750, 45 months up, 63 down, 33 of 141 without a trade, drop $7,241.

**Take it or skip it (2026-12-25, user: "show me examples of what not to trade and to trade for both sell and buy"):** `results/round142/guide.py` -> `guide.json` / `guide.txt`; on the page 3 trades to take and 8 to skip for each side, one broken rule each, with checklist and 4h chart. Average signal at $750, buys and sells, March 2015 to Nov 2026 (overlapping trades counted): all rules fine 225, 28%, +$465; only the wick 97, +$136; body past the 50 82, +$260; no close above / below 641, +$29; one candle late 136, +$62; no crossover yet 897, +$27; wrong hours 600, -$50; 4h 20/50 disagree 55, -$228; wrong side of the 4h 200 31, -$196. No signal in the whole test broke only "price moves away first". The signals with all rules fine are the same as the tested rule (checked in the script).
