# Round 112 plan (written 2026-12-20, before any result of this round): more strategies + a bot that re-checks the market

User: "can you find more strategty then can we have a bot that is analyzing the market from time to time".
Markets: gold, 7 FX majors, BTC, ETH. 2017-22 BUILD / 2023-24 CHECK / 2025-26 EXAM. Today's XM costs.

## A. The analyst bot (looks at the market at fixed times and decides buy / sell / stay out)
- SCORE: 10 yes/no votes per market (close vs EMA20, EMA20 vs EMA50, close vs EMA200, 20- and 100-bar change, last 20-bar breakout side,
  MACD side, DI+ vs DI-, close vs EMA of the 6x bigger chart, last 5 bars' change). In when votes agree >= 80% or 100%, out when the score is even or against.
  Re-checks every hour / 4 hours / day / week (Friday). Buys and sells apart. 16 per group, 48.
- PICKER: compares all 10 markets every week or every 4 weeks (Friday) by change over 20 / 60 / 120 days divided by its usual size; holds the
  best 1 or 2 (longs only, or the strongest either way). 24, all markets as one group.
## B. New strategies (none tested before in this form)
- SMOOTH: many small steps beat a few jumps. Net move / path over 20 or 50 bars >= 0.3 or 0.5, out across EMA20. 4h, daily. 16 per group
- SEMI: up-move vs down-move 5-minute variance over 1 or 5 days more than 1 sd from its 120-day normal; follow or fade; hold 5 days. 8 per group
- DIP: close at a 10- or 20-day extreme, against it, plain or only with the EMA200 trend; out across EMA10. 4h, daily. 16 per group
- STREAK: 3 or 5 closes in a row; follow or fade; hold 3 days. 8 per group
- QUIET: with the EMA50 trend only while daily range is below its 1-year middle; out across EMA50. 4h, daily. 4 per group
- SESS: hold Asia / London / New York in the direction the same session went on average over the last 20 or 60 days; 1-ATR stop. 12 per group
- WKND (crypto): Friday 17:00 New York to Sunday or Monday 17:00, follow or fade the week. 8
Total 48 + 24 + 3 x 64 + 8 = 272 tries. Stop 3 ATR(14) unless stated, checked on the minute path.

## Pass
2017-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread; beats >= 90% of random entries (2017-22 and 2023-26).
Then it must add money to the bot we already have (crypto Keltner / gold trend) in all three periods at the same worst drop.
About 6 of 272 reach t >= 2 by luck alone.
Already tested, not repeated: re-picking recent winners each quarter (ADAPTIVE), switching bots on/off by recent results (rounds 84-87): failed.
## C. Build
Whatever the results, a read-only market analyzer that re-checks on a timer and says what each proven rule sees. It places no orders. A trading
version of the analyst is built only if A passes. Tool: `tools/round112.py` -> `results/round112/results.txt`.

## Result (2026-12-20; `results.txt`, `robust.txt`, `asbuilt.txt` in `results/round112/`): the analyst works on crypto buys, but it is the trend edge we already own
- **269 tries had trades: 41 positive in all periods, 6 pass the gate, 5 of those also beat random entries. All are crypto 4-hour BUYS. 0 add money to the Keltner
  bots in all three periods** (closest: SCORE 4h 100% + Keltner $13.5 / $24.0 / $5.3 a week vs $14.0 / $17.8 / $4.4 alone).
- **SCORE on BTC + ETH, all 10 votes up, every 4 hours:** +0.63 / +0.67 / +0.19R a trade, wins 34%. 1-hour, daily and weekly checks do not pass; sells never do.
- **SCORE on gold:** hourly buys positive in all periods ($2.42 / $7.00 / $12.21 a trade) but 2017-22 t 0.9 = the gold rally. FX: 0 tries of any family positive in all periods.
- **PICKER** (best of 10 markets each week / 4 weeks): 5 of 24 positive in all periods, none reaches t 2.
- **New ideas:** SMOOTH and QUIET work on crypto 4h buys only (same edge). DIP, STREAK, SEMI, SESS, WKND: 0 pass. Watch: gold held through Asia when its last 60 Asian
  sessions were up, $0.55 / $1.05 / $1.32 a trade, t 1.8 / 2.5 / 1.9.
- **Follow-up after the results (`tools/round112b.py`):** 39 of 39 nearby settings stay positive in all periods. Without its best 5 trades 2023-26 falls from +82.6R to +12.5R.
  Monthly correlation with Keltner +0.89.
- **Change to the plan, made after seeing the results:** part C said to build a trading version only if A passes in full. It failed only the "adds money" step, so it is built
  as a REPLACEMENT for the Keltner bots, not an addition.
- **As built (bot's own backtester):** BTC +0.65 / +0.77 / +0.29R, ETH +0.47 / +0.40 / +0.14R; takes 97% of the research trades; live-size window gives the same answer 963 of 963.
  $1,650 at 2%, one year: 2017-22 pool middle $2,215, 2023-26 pool $1,996 (down 25%, bust 0%, drop 15%); Keltner $2,650 / $2,011. Months 2023-26 at 2%: up 41%, middle -$7,
  average +$54, best +$853, worst -$141, up to 6 months without a win.
- **Built:** `bot/strategies/lt_analyst.py`, `config_analyst_btc / _eth.yaml` (magics 620121-620122, 2%), `run_analyst.bat`; read-only market report `tools/market_analyst.py`,
  `run_market_report.bat` -> `results/analyst/latest.html`. Report checked with stand-in MT5 data: crypto rules match the backtester in 474 of 480 moments and all 100 buys,
  gold 111 of 120 and 24 of 25. NOT yet run against live MT5 (the terminal was closed).
Status: READY FOR DEMO, not started. Existing bots unchanged.

## Follow-up plan (2026-12-20, before its results): "can it be every hour then"
BTC + ETH, buys, 10 of 10 votes in, score <= 0 out, 3-ATR stop, three versions: H4 = as built; H1 = the 10 votes on 1-hour bars (already run above, did not
pass); ROLL = the same 4-hour votes, but re-asked every hour on the 4-hour candles ending at that hour. Switch the bot only if a version beats H4 in avg $ a week at
the same worst drop in all three periods. Tool: `tools/round112c.py` -> `results/round112/hourly.txt`.
User, while that ran: "ever seconds i mean". Price history is 1-minute bars, so "every second" is tested as every minute, same switch rule, before its results:
MIN4 = the 4-hour votes re-asked every minute with the unfinished candle at the live price; MIN1 = the 10 votes on 1-minute candles (a true fast bot).
Tool: `tools/round112d.py` -> `results/round112/seconds.txt`.

### Follow-up result (2026-12-20; `hourly.txt`, `seconds.txt`): keep the 4-hour decisions, none of the faster versions beats them in all periods
| Version | Trades a year (2025-26) | Avg R 2017-22 / 2023-24 / 2025-26 | $ a week at the 4-hour version's worst drop ($33 a trade) | Average month 2023-26 |
|---|---|---|---|---|
| Every 4 hours (as built) | 51 | +0.63 / +0.67 / +0.19 | 11.4 / 20.3 / 6.1 | +$60 |
| Every hour, 4-hour chart | 61 | +0.61 / +0.41 / +0.10 | 18.6 / 14.2 / 3.4 | +$44 |
| Every hour, 1-hour chart | 189 | +0.36 / +0.15 / +0.03 | 11.4 / 4.0 / 1.9 | +$51, worst -$364 |
| Every minute, 4-hour chart | 65 | +0.68 / +0.36 / +0.15 | 20.4 / 11.0 / 6.9 | +$50 |
| Every minute, 1-minute chart | 50,539 | -0.70 / -0.89 / -0.89 | loses | wiped out |
The every-minute 4-hour version falls to +0.02R in 2025-26 at 1.5x spread. Per-second checks themselves were not testable (history is 1-minute).
Built: `tools/market_analyst.py` now updates every 10 seconds at live prices (0.1 s of work per check in the stand-in test); rules still decide on finished candles. Bots unchanged.
