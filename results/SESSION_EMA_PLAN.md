# Session EMA Trend System: EMA crossover + trend filter + session window + daily quota (written 2026-11-29, before any result)

User: "explore more combine strategy - also is the crossover ema doesnt work? ... tailor a robust strategy with the things i
mentioned like only trade on that session and if we win 1 or have a quota per day and then we get out of the trade ... be
professional, make it also an industry standard".

Already known: plain EMA/SMA crosses (9/21, 10/34, 20/50, 50/200) failed on their own (`results/yt_hunt/TESTED_FAMILIES.md`),
and a daily target / max loss added to 59,556 scalping setups changed nothing once it could only react to closed trades
(`results/SCALP_DAILYSTOP_PLAN.md`). NOT yet tested: the full desk-style package together - higher-timeframe trend filter,
EMA crossover trigger only in the market's main session, optional trend-strength filter, ATR stop and fixed R target, a
spread cap, one trade at a time, and a daily quota (stop after the first win or after 2 losses), on the standard markets.

## The system (one rule set, the same for every market)
1. **Trend filter (1 hour, completed bars only):** longs only when 1h EMA(50) > EMA(200) and the 1h close > EMA(200);
   shorts only when both are the other way.
2. **Trigger (15-minute bars):** the fast EMA crosses the slow EMA in the trend's direction at a 15-min close
   (pair 9/21 or 20/50). Entry at the next 15-min bar's open (XM ask for longs, bid for shorts).
3. **Strength filter (option):** ADX(14) on 15 minutes > 20 at the signal bar (off / on).
4. **Session window (NY time) for the signal:**
   | Market | core | full | everything flat by |
   |---|---|---|---|
   | 7 FX majors, GOLD | 08:00-11:00 (London / New York overlap) | 03:00-11:00 (London open to NY late morning) | 12:00 |
   | US500, US100 | 09:45-11:30 (opening drive) | 09:45-15:00 | 15:55 |
   | BTCUSD | 09:30-12:00 | 08:00-15:00 | 16:00 |
5. **Risk:** stop = 1.5 or 2.0 x ATR(14) of 15-min bars; target = 1.5R or 2R; otherwise out at the session's flat time.
   Skip the trade if the spread at the signal is more than 10% of the stop distance. One open trade per market.
6. **Daily quota (option):** none, or "1 win / 2 losses": after the first winning trade of the day, or the second losing
   one, no more trades in that market that day. The quota only reacts to trades already CLOSED (no look-ahead).
   For the pooled account a third option: the quota counts for the whole account (first win anywhere = done for the day).
Grid per market: 2 EMA pairs x 2 windows x 2 ADX x 2 stops x 2 targets x 2 quotas = 64; 11 markets (EURUSD GBPUSD USDJPY
USDCHF USDCAD AUDUSD NZDUSD GOLD BTCUSD US500 US100) = 704, plus the pooled 11-market account x 3 quota options = 96.
**800 setups.** Expected false passes at t >= 3 by luck: about 1; CHECK and EXAM decide.

## Part B (added 2026-11-29 before any result, user: "not only for the ema but to everything - tailor something combining
everything you know"): the Session Confluence System
The same session windows, trend filter, stop, target, spread cap, one-trade-at-a-time and daily quota as Part A, but the
trigger is an **equal-weight vote of 7 standard signals** at each 15-min close (each +1 for long, -1 for short; no weights
are fitted, so nothing is tuned to the past):
1. 1h trend (EMA50 vs EMA200 and close vs EMA200, as above)   2. 15-min EMA(9) vs EMA(21)
3. price vs the day's VWAP (from 00:00 NY)   4. close above the previous NY day's high (+1) / below its low (-1), else 0
5. close vs the session's opening range (first 30 minutes of the window: above its high +1, below its low -1, else 0)
6. 20-bar Donchian: close at a new 20-bar high (+1) / low (-1), else 0   7. RSI(14) on 15 minutes above 55 (+1) / below 45 (-1)
Entry each time the vote newly reaches >= V in the trend's direction during the window (V = 5, 6 or 7 of 7, i.e. most or
all signals agree); one open trade per market, and the quota limits re-entries. Grid per market: 3 V x 2 windows x 2 stops x 2
targets x 2 quotas = 48; 11 markets = 528 + pooled 72 = **600 setups**. Same costs and gates.
Together with Part A: 1,400 setups, about 2 false passes at t >= 3 by luck.

## Costs
XM Standard spread recorded minute by minute (`data/m1/`), longs buy the ask, shorts pay the spread over the trade and on
exit. Everything is flat before the 17:00 NY rollover, so no swaps.

## Gates (as the scalping rounds)
- G1 BUILD 2017-22: >= 150 trades (pooled >= 250), average >= +0.05R, per-day t >= 3, >= 4 of 6 years positive.
- G2 CHECK 2023-24: average >= +0.03R, per-day t >= 1.5.
- G3 EXAM 2025-26, run once, for at most the best 10 G2 survivors by CHECK t: average > +0.03R, per-day t >= 2, half the
  months positive.
A pass then gets: trades / month, $ / month at $10 risk, worst month, worst drop, and how it combines with the 7-bot income
system (correlation of monthly results). Also reported for information: the same setups before spread (does the crossover
have any raw edge?) and what the quota changes on average.
Tool: `tools/session_ema.py` -> `results/session_ema/`.

## Result (2026-11-29, `results/session_ema/score.txt`, `configs.csv`): FAILED, 0 of 1,400 pass BUILD, no exam
In dollars at $10 risk a trade (1R = $10, i.e. $500 at 2%): the BUILD bar was an average of at least +$0.50 a trade.
- **Part A (EMA crossover + 1h trend + session + ADX + quota), 800 setups:** G1 0. Average setup -$0.70 a trade after
  spread (-$0.06 before spread: the crossover has no edge even for free); only 15% of setups are positive at all. Best
  single market t +1.6 (AUDUSD), far from 3. Example: US500 EMA 9/21 in the opening drive, 41 trades a year, -$1.41 a
  trade = about -$58 a year.
- **Part B (7-signal vote + session + quota), 600 setups:** G1 0. Average setup -$0.64 a trade after spread (+$0.21
  before spread: a small raw edge, smaller than the spread). Highest: NZDUSD t 3.5 but on too few trades (the spread cap
  leaves ~20 trades per setup, below the 150 minimum) and US100 t 2.6.
- **Daily quota (1 win / 2 losses):** changes the average setup by -$0.01 a trade (market quota) and +$0.10 (whole-account
  quota, still -$0.52 a trade). It caps a bad day but does not turn a losing rule into a winning one - the same finding
  as `SCALP_DAILYSTOP_PLAN.md`.
