# Round 12 plan (written 2026-11-30, before any result)

Non-stop search; scope GOLD, 7 FX majors, BTC, ETH. This round uses NEW data the XM price does not contain (download
approved by the user 2026-11-30, `tools/fetch_crypto_ext.py` -> `data/crypto_ext/`):
- Binance perpetual funding rates, every 8 hours: BTCUSDT from 2019-09-10, ETHUSDT from 2019-11-27.
- Deribit DVOL (30-day implied volatility index, annualised %), hourly: BTC and ETH from 2021-03-24.
- BitMEX funding (from 2016) refused the request (HTTP 403); not used, not worked around.
Coverage checked before writing this plan (dates and row counts only, no returns looked at).

## Common rules
- Trades on XM BTCUSD / ETHUSD 1-hour bars (`data/*_h1.csv`, server time -> UTC), XM spread floor (median recorded spread of
  the last 12 months scaled by price), longs buy the ask, shorts sell the bid, stop first on ties, XM swaps every night
  (scaled by price). One position per market.
- Daily decision at 12:00 UTC (away from the wide XM crypto spread near 00:00 UTC). Uses only data known before 12:00 UTC:
  funding prints up to 08:00 UTC, the DVOL hourly candle that closed at 11:00 UTC, XM bars before 12:00 UTC.
- Entry at the open of the 12:00 UTC 1-hour bar; exit at the open of the 12:00 UTC bar H days later, or at the stop.
- Stop = 2.5 x ATR(14) of UTC daily bars (built from XM 1-hour bars, complete days only). R = profit / stop distance;
  $ = R x $33 (2% of $1,650).
- Daily funding f = mean of the last 3 prints (16:00 yesterday, 00:00 and 08:00 today). Funding rank = share of the
  previous 90 daily values below today's f. DVOL z / rank use the previous 60 daily 11:00-UTC values.

## A. Funding crowding, contrarian (BTC, ETH)
Crowded longs (funding rank >= q) -> SHORT; crowded shorts (rank <= 1 - q) -> LONG. q in {0.90, 0.95} x H in {3, 7} days
= 4 configs x (BTC, ETH, pooled).
Periods: BUILD 2020-01-01 to 2022-12-31 (funding starts 2019-09, 90-day warm-up), CHECK 2023-24, EXAM 2025-26.
Gates (pooled BTC + ETH): BUILD >= 100 trades, average >= +0.10R, per-trade t >= 2.5, both markets average > 0, >= 2 of 3
years up; CHECK average >= +0.05R, t >= 1.5; EXAM average > +0.03R, t >= 1.5, >= half the months up.

## B. New-data filters on the existing crypto Keltner bots (BTC + ETH bot backtests, $33 a trade)
Skip a bot entry when, at its entry time: B1 funding rank >= 0.90; B2 funding rank >= 0.80; B3 DVOL rank >= 0.80.
Pass (portfolio of both bots): the filtered version has a higher average R per trade AND more dollars a month at equal
worst drawdown than the unfiltered bots in BUILD (2020-22 for B1/B2, 2021-06 to 2022 for B3) AND CHECK 2023-24; then
EXAM 2025-26 is shown and must agree on average R per trade.

## C. Implied volatility (DVOL), longs only (BTC, ETH)
- C1 fear spike: DVOL z >= zk -> LONG. zk in {1.5, 2.0} x H in {3, 7} = 4 configs.
- C2 volatility risk premium: VRP = DVOL - realised vol (30 days of XM 1-hour returns, annualised %); VRP rank (previous 60
  days) >= 0.90 -> LONG. H in {3, 7} = 2 configs.
Periods: BUILD 2021-06-01 to 2022-12-31 (DVOL starts 2021-03, 60-day warm-up), CHECK 2023-24, EXAM 2025-26.
Gates (pooled BTC + ETH): BUILD >= 40 trades, average >= +0.10R, per-trade t >= 2, both markets average > 0;
CHECK average >= +0.05R, t >= 1.5; EXAM average > +0.03R, t >= 1.5, >= half the months up.

EXAM is shown only for what passes BUILD and CHECK. Any pass gets the lot-size check at $1,650.
Tool: `tools/round12.py` -> `results/round12/results.txt`.

## Result (2026-11-30, `results/round12/results.txt`, checks in `results/round12/check.txt`): 2 filters pass, 0 new strategies
- A funding crowding, contrarian: 0 of 4. BUILD pooled -0.04 to +0.00R (t -0.9 to +0.0); CHECK -0.02 to +0.05R. Funding
  extremes do not predict BTC / ETH direction over 3-7 days on XM prices.
- C implied volatility longs: 0 of 6. All lose or are flat in BUILD 2021-06 to 2022 (-0.09 to +0.04R) and all clear CHECK
  2023-24 (+0.11 to +0.48R, t 1.7-2.7): buying fear worked only in the bull market (round 13 tests 2025-26).
- B filters on the crypto Keltner bots ($33 a trade, BTC + ETH):
  - B1 skip if funding rank >= 0.90: PASS. BUILD +0.59 -> +0.64R ($64.6 -> $68.6/mo at equal drop); CHECK +0.56 -> +0.69R
    ($78.5 -> $86.6/mo); EXAM +0.14 -> +0.17R ($17.4 -> $20.9/mo), skipping 9 / 11 / 3 trades.
  - B2 skip if funding rank >= 0.80: fail (in CHECK it skipped winners: BTC skips averaged +1.06R).
  - B3 skip if DVOL rank >= 0.80: PASS. BUILD +0.09 -> +0.11R; CHECK +0.56 -> +0.69R (less money, $78.5 -> $73.1/mo, but
    $81.3 at equal drop); EXAM +0.14 -> +0.21R ($17.4 -> $23.7/mo, drop -$541 -> -$480).
  - Post-hoc checks (not part of the verdict): the funding filter's skipped trades lost in CHECK and EXAM at every
    threshold 0.85-0.95 (random skips do as well 1-7% of the time in CHECK) but broke even in BUILD (p 26%). The DVOL
    filter is weaker (p 18-39% at 0.80; in CHECK its skipped trades still made +0.16R). Both together: EXAM $17.4 ->
    $27.2/mo, drop -$541 -> -$466; CHECK $78.5 -> $76.3/mo, drop -$328 -> -$295.
  - Lot size at $1,650 unchanged (filters only skip trades): BTC Keltner smallest position about $25 (needs $841+),
    ETH $2.06 ($69+), both trade at 2%.
  - Live use would need the bot to read Binance funding / Deribit DVOL at entry. The bots were NOT changed.
