# Round 60 plan (written 2026-12-01, before any result): does the storm score pick better second-leg trades?

Round 31 built a "storm score": a walk-forward model that predicts whether a 1-ATR move comes within 8 hours (timing is
predictable, AUC 0.73-0.82; direction is not). Round 32 used it on Keltner / Donchian entries: 0 of 6 passed, but entries
in predicted-calm hours did worse (watch). The second leg already knows the direction (the move is under way); the storm
score might tell whether the move still has fuel. Own design, no questions. Trades: the round 53 30-minute and round 51
2-hour crypto second legs (BTC + ETH, today's XM costs and the 1.5 x spread run). Scores: round 31 TIMING scores with
the round 32 cut-offs (from earlier years only: BUILD / CHECK cut-offs from data before 2023, EXAM from before 2025).

## Candidates (4)
- STORM-ONLY: keep a second-leg entry only if the storm score at entry is in the top 30% (>= the 70% cut-off).
- NOT-CALM: drop entries whose storm score is in the bottom 30% (< the 30% cut-off).
Each on the 30-minute and the 2-hour second leg.

## Pass - as round 32, in BOTH 2023-24 and 2025-26
1. Kept trades average more R than removed trades.
2. Kept average beats >= 95% of 1,000 random filters keeping the same number of trades.
3. $/month at equal worst drop (kept $/month x all drop / kept drop) >= all trades' $/month.
4. Step 1 also holds at 1.5 x today's spread.
2017-22 shown for reference (scores there are in-sample).
Tool: `tools/round60.py` -> `results/round60/results.txt`.

## Result (2026-12-01, `results/round60/results.txt`): 0 of 4 pass - STORM-ONLY on the 30-minute leg is a near miss (watch)
| Filter | 2023-24 kept vs removed | beat random | 2025-26 kept vs removed | beat random | $/month at equal drop |
|---|---|---|---|---|---|
| 30-minute STORM-ONLY | +0.21R vs 0.00R | 87% | +0.31R vs -0.04R | 84% | $53 -> $76 / $61 -> $89 |
| 30-minute NOT-CALM | +0.13R vs +0.24R | 36% | +0.21R vs -0.09R | 64% | $53 -> $47 / $61 -> $73 |
| 2-hour STORM-ONLY | +0.65R vs +0.02R | 77% | +0.39R vs +0.10R | 63% | $63 -> $72 / $29 -> $33 |
| 2-hour NOT-CALM | removes 1 / 4 trades | 93% / 56% | | | ~ no change |
- In plain words: second-leg trades taken when a big move is predicted ("storm") did better in every period, and keeping
  only those cut the worst drop (2025-26: -$871 -> -$649 at $33 a trade) - but the difference is not big enough to rule
  out luck (84-87%, needs 95%). Same pattern as round 32: the storm score helps a bit, never provably.
Status: FAILED (0 of 4). 30-minute STORM-ONLY = watch. Live bots NOT changed.
