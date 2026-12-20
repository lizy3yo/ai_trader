# Round 28 plan (written 2026-12-01, before any result): high reward-to-risk setups (1:10, 1:20, 1:30, let it run)

The user asked for setups that risk 1 to make 10, 20, 30 or more. Own design, no questions. Markets: GOLD, EURUSD, GBPUSD,
USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (XM minute data, New York time).

The arithmetic first: a 1:10 trade breaks even at a 1-in-11 win rate (9.1%) before costs. If entries are random and price
moves like a coin toss, 1 in 11 is exactly what you get, so a big ratio alone earns nothing and costs make it a loss. The
edge has to come from WHEN the trade is taken (moments when big moves are more likely than usual) and from a stop placed
where price should not go if the idea is right. A tight stop also makes costs bigger in R: the spread is a bigger share
of a small stop, and the overnight swap is charged on a bigger position. So every setup below is checked against random
timing with the same stop size, and judged at today's XM costs (round 27 rule).

## The four setups (each with two versions = 8 entries)
Common: signals on closed bars only; market entries fill at the next minute's open (buy at the ask, sell at the bid);
stop-order entries fill when the bid crosses the level (longs pay the ask). Every stop sits one spread beyond its level.
Skip any trade whose stop distance is under 3 x the spread at entry. One trade at a time per market and version.
Daily bars use the 17:00 New York day; ATR = 14-day average range of completed days; trend = yesterday's close vs EMA(50).

- **A. Squeeze box breakout.** At each hour close, if the range of the last W hours is <= k x daily ATR, place a buy stop
  above and a sell stop below the box for the next W hours (first one filled cancels the other). Stop = other side of the box.
  A1: W = 8, k = 0.30. A2: W = 24, k = 0.60. Time limit 7 days.
- **B. Trend pullback, small trigger.** Daily uptrend = yesterday's close above daily EMA(50) and a new 20-day high made in
  the last 10 days (mirror for shorts). On B1 15-minute / B2 1-hour bars: at least one of the last 6 bars closed below the
  bar EMA(20) (a pullback), then a bar closes above the highs of the 3 bars before it and above EMA(20): buy at the next
  open. Stop below the lowest low of the last 6 bars. Skip if the stop is wider than 0.5 x daily ATR. Time limit 14 days.
- **C. Breakout with a tight stop.** Buy the first touch above the highest high of the last N days (sell below the lowest
  low), only on days that opened inside the range. Stop = level -/+ 0.25 x daily ATR. C1: N = 20. C2: N = 55. Time limit 28 days.
- **D. Stop-hunt reversal (the "ICT 1:10" claim).** Price pokes beyond a level, then a 5-minute bar closes back inside
  within 60 minutes: trade back the other way at the next open, stop beyond the highest high (lowest low) of the poke.
  D1: yesterday's high / low, pokes 03:00-16:00 NY. D2: the Asian range (19:00-02:59 NY), pokes 03:00-11:00 NY.
  Exit by 16:55 NY the same day.

## Exits (on every entry)
Fixed targets at 10R, 20R, 30R, and a RUNNER (no target: once +5R is reached the stop trails 5R behind the best price),
each with the stop and the time limit above. 3R and 5R are shown for reference only and cannot pass.
Costs: today's XM spread (`tools/round27.py` mode "today"), XM swaps per night (price-scaled, round 27 fix). R = profit /
stop distance from the fill. $ = R x $33. Groups (trades pooled): FX (7 majors), GOLD, CRYPTO (BTC + ETH)
-> 8 entries x 4 exits x 3 groups = 96 candidates.

## Pass (each candidate) - ALL of
1. BUILD 2017-22: >= 100 trades, average >= +0.20R, monthly t >= 2.0, >= 4 of 6 years up, more than half of the group's
   markets positive (FX >= 4 of 7, crypto both), and the average beats >= 95% of 200 random-timing draws (each trade
   replaced by one taken on a random day within +-60 days at the same clock time, same side, same stop size in ATR,
   same exits).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; and at 1.5 x today's spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26 (shown only for candidates that pass 1-2): average > 0 and $/month > 0.
Also shown: win rate, average win, longest losing streak, worst drop in $, $/month at $33, and the old recorded-spread
BUILD average. Lot-size check at $1,650 for any pass.

Analytic note shown with the results: today's spread as a share of a stop one-tenth of a day's range, per market.
Tool: `tools/round28.py` -> `results/round28/results.txt`.

## Result (2026-12-01, `results/round28/results.txt`, `results/round28/extra.txt`): 2 of 96 pass on paper, 1 worth anything
Fix made before any result was seen: the A boxes counted minute rows, so gold's daily 1-hour pause made every 24-hour box
look too long (A2 found 0 gold setups); boxes now use clock time. Trade path checked against a slow minute-by-minute
version (40 of 40 match) and swaps against `round7.swap_cost` (600 of 600); two 30R exam trades re-checked by hand from
the raw XM minute file (BTC short 2026-01-29 at 86,056 -> target 65,808 on 2026-02-05; ETH long 2025-05-07 at 1,876 ->
2,641 on 2025-05-13, stop never touched).

**PASS: CRYPTO C1 30R** (BTC + ETH: first touch of the 20-day high / low, stop 0.25 daily ATR beyond it, target 30R, 28 days max)
| Period | Trades | Win | Avg | $/month at $33 | t | Worst drop | Longest losing streak | Best 5 trades / the rest |
|---|---|---|---|---|---|---|---|---|
| 2017-22 | 326 | 16% | +2.16R | $322 | 4.21 | -$1,122 | 21 | +163R / +541R |
| 2023-24 | 168 | 8% | +0.74R | $170 | 1.01 | **-$1,882** | **46** | +148R / -24R |
| 2025-26 | 139 | 12% | +1.08R | $215 | 1.69 | -$1,150 | 21 | +145R / +4R |
- Beats random timing 95% (exactly the bar); 1.5x spread +2.00R / +0.80R; old recorded spreads +1.42R (2017-22).
- Weak spots: two gates passed at the edge (random 95%, 2023-24 t 1.01); its neighbours fail (20R: 2023-24 t 0.71;
  55-day 30R: beats random only 40%), so most of the profit is the crypto trend itself, not the breakout timing
  (random-timing copies make +1.51R). Profit after 2022 comes from about 5 trades per two years. Monthly correlation with
  the Keltner bots +0.17 / +0.63 / +0.69. Stop = 0.5-1.4% of price -> $33 risk = $2,000-6,300 of coin (XM margin 1%).
- At $33 a trade the 2023-24 drop (-$1,882) is more than the $1,650 account. Sized to a ~$400 worst drop (~$7 a trade,
  0.45%): about $70 / $37 / $47 a month; BTC's smallest position then risks $7-16, so some BTC trades would be skipped.
- Status: PASS of the pre-registered gate, very bumpy -> demo-only candidate at small risk. No bot written, live bots NOT changed.

**Pass on paper, worthless: CRYPTO A1 runner** (8-hour squeeze box, 5R trailing runner): $136 / $128 / $7 a month,
2025-26 avg +0.01R with a -$1,923 drop.

**Everything else fails** (94 of 96): every FX setup loses (spread = 18-56% of a stop one-tenth of a day's range; gold 5%);
the stop-hunt "ICT 1:10" setups lose on FX (-0.18R), gold (~0) and crypto; gold's tight-stop breakouts are positive
(55-day 10R +0.81R, 2023-24 +0.80R) but too few trades (91, t 1.94) -> watch item.
Context: the live crypto Keltner bots already land 1:10+ winners (9 of 403 trades >= 10R, best 16.7R, average win 3.9x the
average loss); their best 10% of trades make all the profit.
