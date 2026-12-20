# Making the Nasdaq / S&P volatility breakout stronger with standard day-trader filters (written 2026-11-29, before any result)

User: "what can we do right now is have a proper strategy ... dont stop until you found one or tailored one".
After 100,000+ setups, the one intraday strategy that passed is the volatility breakout (US100 and US500, NY session,
open +/- 0.5 x yesterday's session range, one trade a day, stop at the 09:30 open, flat 15:55; `WHAT_WORKS.md` section E).
It already has the user's wishes built in: one session, one trade a day, then done. Its weakness is size: about +$1.12 a
trade on US100 and +$0.75 on US500 at $10 risk. This round asks whether classic filters from the day-trading literature
(Crabel, Williams, Raschke) pick out its better days.

## Filters (each a skip rule on the existing trade lists `results/daytrade/vbo_multi_trades.pkl`; nothing re-tuned)
Daily XM bars (`data/us100cash_d1.csv`, `data/us500cash_d1.csv`), only days BEFORE the trade day:
1. NR20: yesterday's range below its 20-day average (quiet day -> expansion, Crabel)
2. NR4: yesterday's range the smallest of the last 4 days (Crabel)
3. Inside day: yesterday inside the day before (Crabel / Raschke)
4. Trend 50: breakout in the direction of the close vs the 50-day average
5. Trend 200: same with the 200-day average
6. Hot market: ATR(20) > ATR(100)          7. Calm market: ATR(20) < ATR(100)
8. With yesterday: breakout in the direction of yesterday's candle   9. Against yesterday: the opposite
9 filters x 2 markets = 18 tests.

## Pass (all needed, fixed now)
Same periods as before: BUILD 2017-22, CHECK 2023-24, EXAM 2025-26.
- In EACH period the filtered trades beat the unfiltered ones on BOTH average $ a trade AND risk-adjusted return
  (average / standard deviation x sqrt(trades a year)), and BUILD per-day t >= 3;
- and the filter must pass on BOTH US100 and US500 (the same idea should work on both indices; this also cuts luck:
  18 tests, pure-chance passes on both markets are well under 1).
A pass is shown in dollars: trades a month, $ a trade, $ a month on $500 / $1,000 at 2%, worst month.
Tool: `tools/vbo_filter.py` -> `results/daytrade/vbo_filter.txt`.

## Result (2026-11-29, `results/daytrade/vbo_filter.txt`): FAILED, 0 of 9 filters pass on both indices
Unfiltered (dollars at $10 risk): US100 +$1.10 / +$1.40 / +$0.79 a trade (BUILD / CHECK / EXAM), US500 +$0.71 / +$0.64 / +$0.89.
- Closest: **Hot market** (only trade when ATR20 > ATR100): US100 better in all three periods (+$1.67 / +$2.31 / +$1.37,
  about 7-8 trades a month instead of ~16), US500 better in BUILD and EXAM but not CHECK (+$0.59 vs +$0.64) -> fail by the
  rule. Its mirror, **Calm market**, is the weakest on both (US100 2025-26 +$0.03, US500 -$0.19 a trade) -> WATCH: on the demo,
  note whether calm-market days keep losing; do not change the bot on this evidence.
- NR20 / NR4 (Crabel quiet-day filters) help in 2017-24 but are worse in 2025-26 on both; trend 50 / 200-day filters,
  inside days and yesterday's direction do not help consistently.
Futures follow-up dropped: the breakout stop is now ~165 Nasdaq points, i.e. $330 a micro-futures (MNQ) contract, so 2% risk
needs ~$16,500 - not usable on a $500 account.
