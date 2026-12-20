# Round 39 plan (written 2026-12-01, after round 38, before running this): follow the ETH vs BTC divergence

**Honesty note:** this idea was formed after seeing round 38 on ALL periods (the snap-back lost strongly, much worse than
random timing, so divergences seem to continue). The four mirror versions below have therefore been "seen" - they can
at most become a watch item for a demo forward test, never a clean pass. To get some fresh evidence, four NEW parameter
sets (never looked at) are run alongside and judged on their own.

## Rule (round 38 with the side flipped)
Spread s = log(ETH) - beta x log(BTC) (beta from earlier hours' returns), z-score over the lookback, decided at hour
closes. z >= +Z: BUY ETH and SELL beta x as many dollars of BTC (ETH is pulling ahead - follow it); z <= -Z: the
reverse. Exit at the next minute's open after: z reaches +-4 on the same side (target), z crosses back to 0 (stop), or 10
days. Buys at the ask, sells at the bid, swaps on both legs. 1R = a 2-standard-deviation spread move (as round 38);
$ = R x $33.
- **Mirror (seen)**: Z 2.0 / 2.5 x lookback 10 / 30 days.
- **Fresh (unseen settings)**: Z 1.5 / 3.0 x lookback 5 / 20 days.

## Pass - as round 38 (BUILD 2017-22 >= 100 trades, avg >= +0.10R, t >= 2.0, >= 4 of 6 years up, beats >= 95% of random
timing; CHECK 2023-24 avg > 0, t >= 1.0, 1.5 x spread > 0; EXAM 2025-26 avg > 0, $/month > 0). A pass among the FRESH
settings with the mirror versions also positive = watch item for a demo forward test; nothing is promoted without one.
Lot-size check (BTC 0.01 lot ~ $900 of coin, ETH 0.02 lot). Tool: `tools/round39.py` -> `results/round39/results.txt`.

## Result (2026-12-01, `results/round39/results.txt`): 0 of 8 pass - both directions lose after 2022 (costs)
Following the divergence makes money in 2017-22 (mirror Z2/10d +0.25R, t 2.63, beats random 100%; fresh Z3/5d +0.36R,
t 2.29) but loses in 2023-24 (-0.05 to -0.32R) and 2025-26 (-0.09 to -0.33R) in all 8 settings. Round 38's snap-back ALSO
loses in those years, so the costs decide it: from the two mirror results the round-trip cost is about 0.31R a trade
(two legs' spreads in and out plus both legs' swaps), more than the gross edge after 2022 (about +0.18R).
Status: FAILED. ETH/BTC pair trading at XM costs is closed. No bot written, live bots NOT changed.
