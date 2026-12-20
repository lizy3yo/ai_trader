# Gold trend rules with a bull-market switch (written 2026-11-28, before any result)

Why: `results/DEEP_HISTORY_PLAN.md` showed that the gold long-trend rules that worked in 2017-2026 lost or went flat in
2013-2016 (gold fell from $1,600 to $1,050, then ranged), and the live bot's own rule made only +0.04R a trade then
(vs +0.35R in 2017-26). Their profit depends on gold being in a bull market. To use them "in the present" safely, a
rule should switch them off when the bull market ends. One switch, fixed now: **trade only when the last daily gold close
is above its 250-day simple average** (computed from the daily file since 2001; known before the day starts).

## Members (picked on 2017-26 earlier, so only 2013-2016 is blind for them)
- The live bot rule (`trend_donchian`, 360-hour breakout, EMA400, SL 3 / TP 5 ATR) from the bot's own backtester.
- The 18 gold entries of the 2017-26 robust list (`results/deep_history.txt`), from `tools/adaptive.py`
  (2017-26: recorded 1-minute spreads; 2013-16: median-spread model).
Ensemble = all members traded together, each trade risking the same amount.

## Test
Each member and the ensemble, with and without the switch, in 2013-06..2016 (blind) and 2017-2026.
The switch is applied to entries only (a trade already open runs to its own exit).

## Pass (switch)
Ensemble with the switch: 2013-16 average R >= 0 (does not lose in the bear years) AND 2017-26 average R at least 80% of
the no-switch value AND 2013-2026 per-day t >= 3. Then it is a candidate upgrade for the live gold bot, to be
demo-tested. Reported: trades per month, $ a month at $10 risk, worst month / drop, R by year.

## Result (2026-11-28, `results/gold_regime.txt`): FAILED
The switch makes the bear years WORSE: ensemble 2013-16 -0.047R without it, -0.217R with it (the bull signals of 2014
and 2016 were false starts). 2017-26: +0.192R -> +0.233R. The bot rule: 2013-16 +0.037R (44 trades) -> -0.101R (17).
The ensemble's profit is 2019-20 and 2024-25 (gold bull runs); 2014, 2016-18, 2021 and 2023 lose. With 18 members open
at once, its worst drop at $10 a trade is about -$2,900: not usable on $500.
