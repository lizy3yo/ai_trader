# Round 16 plan (written 2026-11-30, before any result; written while round 15 was still running)

Non-stop search, no questions (user). Scope: GOLD, 7 FX majors, BTC, ETH. Day-trading families not tested before.
Common rules as round 14: XM 1-minute bars with the XM spread floor, minute-open fills, longs buy the ask, stop first on
ties; no window crosses the 17:00 New York rollover (no swap). Stop 2 x sigma; R = profit / sigma; $ = R x $33.
Gates (pooled where several markets): BUILD 2017-22 >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years up;
CHECK 2023-24 >= +0.03R, t >= 1.5; EXAM 2025-26 > +0.03R, t >= 2, >= half the months up. EXAM only after BUILD + CHECK.

## A. Home-currency time-of-day pattern (Ranaldo 2009, J. Banking & Finance)
A currency tends to weaken during its own country's working hours and strengthen during the other side's hours.
Home windows (local clocks, every weekday): USD 08:00-16:00 New York; EUR and CHF 08:00-13:00 Frankfurt; GBP 08:00-13:00
London; JPY 09:00-15:00 Tokyo; AUD 10:00-16:00 Sydney; NZD 12:00-17:00 Wellington (later start keeps it after the 17:00 NY
rollover). USDCAD is left out (Toronto hours = New York hours).
- A1 foreign-home leg: during the foreign currency's window, trade AGAINST it (short EURUSD / GBPUSD / AUDUSD / NZDUSD,
  long USDJPY / USDCHF).
- A2 US-home leg: during 08:00-16:00 New York, trade against the USD (long EURUSD / GBPUSD / AUDUSD / NZDUSD, short
  USDJPY / USDCHF).
Sigma = sd of the same window's move over the previous 60 days. 2 configs x 6 pairs + pooled.

## B. Gold catching up with the dollar (minute lead-lag scalp)
At each minute close from 03:00 to 15:45 New York: r_E, r_G = EURUSD and GOLD log returns over the last 5 minutes;
z = r / sd of that market's 5-minute returns over the previous 7,200 minutes. If z_E >= 2.5 (dollar falling fast) and
z_G <= 0.5 (gold has not followed) -> BUY gold at the next minute open; if z_E <= -2.5 and z_G >= -0.5 -> SELL gold.
Hold H minutes, exit at the minute open (or the stop). Sigma = sd of gold's H-minute moves over the previous 7,200
minutes. One position at a time. H in {5, 15} = 2 configs, single market (GOLD).

Any pass gets the lot-size check at $1,650. Tool: `tools/round16.py` -> `results/round16/results.txt`.

## Result (2026-11-30, `results/round16/results.txt`): FAILED, 0 pass
- A home-currency time of day: A1 (against the foreign currency in its home hours) BUILD -0.12R a trade (AUD / NZD worst,
  -0.20 / -0.27R: Asian-hours spreads); A2 (against the USD in New York hours) -0.06R. Every pair negative in BUILD and
  CHECK. The Ranaldo pattern is not tradable on XM in 2017-24.
- B gold catching up with EURUSD: -0.46R (5 min) and -0.26R (15 min) a trade; gold has already followed by the next
  minute, and the trade pays the spread into a fast market.
