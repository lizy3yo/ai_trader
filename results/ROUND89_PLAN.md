# Round 89 plan (written 2026-12-03, before any result): add the shelved crypto second / third legs as extra streams

Rounds 51 and 53 passed more crypto "join the move" versions than the system uses (it only has the 30-minute second
leg). They were shelved because they overlap the live crypto rules (correlation 0.5-0.9). Round 88 showed a truly
independent but weak stream does not help; this round tests the opposite: strong (t 3-4) but overlapping streams. Own
design, no questions. Same yardstick as rounds 84 / 88 ($33 a trade; days lost = worst drop / $ a trading day).

## Candidates (BTC and ETH each, trades at today's costs from `results/round51/today/trades.pkl` and
`results/round53/today/sl_*.pkl`)
V1 second leg 2-hour (round 51) | V2 second leg 1-hour (round 53) | V3 third leg 2-hour (round 53) | V4 second leg
4-hour (round 26 / 51) | V5 all four. Chosen: highest 2017-22 $ a day / |worst drop| of the system with it added.
## Works if
Added at $33 a trade to the 10 streams: days lost lower AND $ a day higher than the 10 streams in BOTH 2023-24 and
2025-26. Shown: each candidate's own $ a day, its monthly correlation with the 30-minute leg and the BTC / ETH Keltner.
Then the $1,000 question as round 84. Tool: `tools/round89.py` -> `results/round89/results.txt`. Live bots NOT touched.

## Result (2026-12-03, `results/round89/results.txt`): does not work as pre-registered (one post-hoc watch item)
- Alone (BTC + ETH): 2h second leg $3.3 / $2.9 / $1.3 a day; 1h second leg $3.9 / $2.1 / $1.9; 2h third leg $2.4 /
  $2.4 / $1.2; 4h second leg $2.9 / $2.7 / $0.6. Monthly correlation with the 30-minute leg +0.41 to +0.76, with the
  Keltner bots +0.67 to +0.95 (overlapping, as expected).
- Chosen on 2017-22: V5 all four added: $26.7 / $23.9 / $18.4 a day but worst drop -$1,333 / -$1,200 / -$1,586, days
  lost 50 / 50 / 86 (10 streams: 69 / 40 / 80) -> worse in 2023-24 and 2025-26 -> does not work.
- Post-hoc (NOT a pass): V3 third leg 2h alone would have passed (days lost 63 / 37 / 78, $16.5 / $16.3 / $14.6 a day)
  -> watch item; only a forward demo can confirm it.
- $1,000 with V5: $7.43 a trade for a $300 worst drop in 2017-22 -> $6.0 / $5.4 / $4.2 a day (drop -$270 / -$357 in
  2023-24 / 2025-26); $30 a day in 2023-26 needs $47 a trade -> -$2,239 worst drop.
Status: FAILED (third leg 2h = watch). Live bots NOT changed.
