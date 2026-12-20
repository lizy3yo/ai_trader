# Round 73 plan (written 2026-12-03, before any result): the user's EMA-fan staircase on BTC / ETH

Rounds 69-72: the user's EMA 8 / 13 / 21 fan staircase cannot be tailored into a winner on XM gold - most fan-openings
fizzle. The one market where "a move that is under way keeps going" was proven is crypto (the second leg, rounds 26 /
51-56). So: the user's exact pattern, tailored the same fair way, on BTCUSD and ETHUSD. Own design, no questions.
XM minute data, New-York clock, today's XM costs and swaps; BTC and ETH pooled.

## Versions (48), round 71 rules otherwise
- Bar sizes 15, 30, 60, 120 minutes; all hours (crypto trades all week).
- Trigger FAN (the fan opens after 10 bars without it) or POWER (plus body >= 1 ATR and tick volume >= 1.5 x average).
- Exits E8, E21, T2 (2-ATR safety stop, at most 240 bars). Sides BOTH or LONG. No trend filter.
1R = the 2-ATR stop; $ = R x $33.

## Selection - on 2017-22 ONLY
Qualifies if in 2017-22: >= 100 trades, average >= +0.10R, monthly t >= 3.0, >= 4 of 6 years up, both coins positive.
Top 3 by t are the finalists; shown: how many of 48 are positive in 2017-22.
## Finalists' one try - as round 71
Beats >= 95% of random-timing draws (2017-22); 2023-24 average > 0 and t >= 1.0; 1.5 x spread 2017-22 and 2023-24 > 0;
2025-26 average > 0 and $/month > 0. Also shown: monthly correlation with the 30-minute crypto second leg (round 53),
hold time and lot check.
Tool: `tools/round73.py` -> `results/round73/results.txt`.

## Result (2026-12-03, `results/round73/results.txt`): 3 qualified on 2017-22, all 3 fail on unseen years
| Finalist (chosen on 2017-22) | 2017-22 | 2023-24 | 2025-26 |
|---|---|---|---|
| 2-hour FAN, EMA21 exit, both sides | 571 trades, +0.37R, $96/mo, t 3.46, beats random 100% | -0.02R, $-8/mo | -0.08R, $-29/mo |
| 2-hour FAN, EMA21 exit, long only | 285, +0.68R, $89/mo, t 3.43 | +0.12R, $23/mo | -0.29R, $-44/mo |
| 2-hour FAN, 2R target, long only | 285, +0.31R, $40/mo, t 3.12 | -0.14R, $-26/mo | -0.14R, $-21/mo |
- After selection: 8 of 48 versions positive in 2023-24, 11 of 48 in 2025-26. The fan-opening entry worked on crypto in
  2017-22 and stopped working after - the same fate as the other early-entry crypto edges (rounds 41-42).
- The difference to the crypto second leg (still positive in 2023-26): the fan entry buys when the move STARTS (most
  starts fizzle); the second leg buys only once the move has already run 2 ATR. The second leg is the working,
  tailored form of the user's "catch the staircase" idea.
Status: FAILED (0 of 3 finalists). Live bots NOT changed.
