# Round 48 plan (written 2026-12-01, before any result): scale-out versions of the crypto 1:30 breakout (round 28 pass)

Round 28's one real pass (CRYPTO C1: first touch of the 20-day high/low, stop 0.25 ATR beyond, 30R target, 28 days)
made money in all three periods but was very bumpy: win rate 8-16%, up to 46 losses in a row, a -$1,882 drop at $33.
Classic fix: split the position - half takes a nearer profit, half rides to 30R (or trails). The two halves behave
exactly like two separate positions with those exits, so every version comes straight from round 28's trades
(`results/round28/<tag>/trades_<SYM>.pkl`, R per exit, today / 1.5 x spread / old spreads, and the random-timing copies).

## Candidates (5), each = half the risk on each exit
3R + 30R, 5R + 30R, 10R + 30R, 5R + runner (5R trail), 10R + runner. $ = R x $33 for the whole position.

## Pass - round 28's gates, plus a pain test
1-3. Round 28's BUILD / CHECK / EXAM gates (>= 100 trades, avg >= +0.20R, t >= 2.0, >= 4 of 6 years up, both coins up,
     beats >= 95% of random timing; CHECK avg > 0, t >= 1.0, 1.5 x spread > 0; EXAM avg > 0, $/month > 0).
4. Less pain than the 30R original: longest losing streak AND worst drop smaller in both 2023-24 and 2025-26.
Shown: $/month next to the original, and the size needed for a ~$400 worst drop. Tool: `tools/round48.py`.

## Result (2026-12-01, `results/round48/results.txt`): 0 of 5 pass
Scaling out does cut the pain (3R + 30R: longest losing streak 12 / 10 vs 46 / 21, worst drop -$1,311 / -$621 vs
-$1,882 / -$1,150 in 2023-24 / 2025-26) but cuts the profit about as much, and 2023-24 drops under the t >= 1.0 bar
(0.86-0.93). Sized to the same ~$400 worst drop, the money is the same or less: original $115 / $36 / $75 a month,
3R + 30R $86 / $27 / $74, 10R + 30R $130 / $28 / $70. Runner halves beat random only 89-90%. Status: FAILED - the
original 30R version stays the reference (demo-only at ~$7-11 a trade). No bot written, live bots NOT changed.
