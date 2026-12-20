# Scalping round 5: daily profit target and daily max loss (written 2026-11-28, before any result)

User: "tailor strategies for the 7 FX majors, gold, BTC and the indices, scalping. Also add: if it hits a target per day it
stops trading, and if it hits a max loss per day it also stops trading (add this, don't change the rest with it)."

## Trades (nothing new is tuned on the rules themselves)
The round-3 trade lists (`results/scalp3/trades_*.pkl`, engine `tools/scalp_search3.py`): 10 rule families (opening-range
breakout / fade, RSI(2) fade, Bollinger fade, big-bar continuation / fade, hour-of-day hold, previous-day high / low
breakout / sweep fade, VWAP fade, Donchian), 5- and 15-minute signals, stop / target grids, cost gate none / 10% / 5% of
ATR, sides long / short / both, on EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, ETHUSD, US500,
US100, US30, GER40, plus every setup pooled over all 14 markets ("ALL" = one account trading it everywhere).
XM recorded spread minute by minute; every trade flat by 16:55 NY. 59,556 setups.

## The add-on (applied on top, the original "no daily stop" is kept as one of the options)
Trading day = 17:00 NY to 17:00 NY. Trades are taken in entry order; after each trade, the day's running result is checked:
- daily target T: once the day is at +T R or better, no more trades that day (T = none / +1 / +2 / +3 R);
- daily max loss L: once the day is at -L R or worse, no more trades that day (L = none / 1 / 2 / 3 R).
16 combinations per setup (none / none = the original). On $500 at 2% (1R = $10): +2R = stop after +$20, -2R = stop
after -$20. About 950,000 setup x add-on combinations.

## Gates (as rounds 1-3)
G1 BUILD 2017-22: >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years positive.
G2 CHECK 2023-24: average >= +0.03R, per-day t >= 1.5.
G3 EXAM 2025-26, once, for at most the best 10 by CHECK t: average > +0.03R, per-day t >= 2, half the months positive.
Luck: with ~950,000 tries, ~1,300 would clear t >= 3 by chance alone; G2 and G3 decide.
Also reported (information): how much each add-on changes the average setup, and how often it turns a losing setup
into a winning one.

## First pass (2026-11-28, `tools/scalp_dailystop.py score` -> `results/scalp5/score.txt`) and a timing flaw found in it
952,320 combinations; G1 724, G1 + G2 241, and all 241 are pooled "ALL" setups (not one single-market setup survives),
almost all with a 1R daily max loss. The first pass applied the daily stop in entry order as if each trade's result were
known before the next entry. On the pooled account many trades open at the same minute on several markets (e.g. the NY
opening-range breakout, the 11:00 hour hold), so "stop after the first loss" was skipping trades that in real life were
already open: look-ahead. Amendment (written before the fixed results): the 241 survivors are re-scored with real exit
times (`tools/scalp_dailystop_fix.py`): the stop only reacts to CLOSED trades, and trades already open keep running.
Same gates; the exam runs only on setups that still pass G1 + G2 with real timing.

## Result with real timing (2026-11-28, `results/scalp5/fixed.txt`): FAILED, 0 of 241 pass, no exam
Once the daily stop can only react to closed trades, the first-pass edge disappears: e.g. pooled NY 60-min opening-range
breakout, longs, 5-min, stop 2.5 ATR, target 1R, 1R daily max loss: first pass build +0.115R (t 4.4) -> real timing
+0.023R (t 0.8), the same as with no daily stop at all (+0.017R). G1 7, G1 + G2 0 of 241.
What the daily target / max loss does: for setups that trade at most once a day per market it changes nothing (median
change 0.000R per trade and per day across all 59,556 setups); on the pooled account it only looked useful because of the
look-ahead. A daily stop is a good safety rule (it caps a bad day), but it does not create an edge: it can only skip
trades, and skipping trades whose results you cannot know in advance leaves the average where it was.
