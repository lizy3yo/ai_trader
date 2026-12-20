# Round 88 plan (written 2026-12-03, before any result): add an FX stream - the yen trend (USDJPY 1-hour Keltner long)

Rounds 84-87 showed the losing stretches come from small edges adding up bad luck, and the only cure that always works
is MORE uncorrelated streams. Every stream today is gold, crypto or a stock index; there is no FX stream. The one FX
rule that held up in two separate eras is the deep-history watch item (`results/DEEP_HISTORY_PLAN.md`): USDJPY 1-hour
Keltner(EMA 50, 2.5 ATR) breakout, longs only, exit on a close back under the EMA, stop 2 ATR, at most 300 bars
(2011-16: +0.317R t 2.3, never used to pick it; 2017-26: +0.167R). It was shelved as too small alone (~$12 a month at $10
a trade). This round asks whether it earns its place as an 11th stream. Own design, no questions. Trades from
`data/adaptive/trades.pkl` (XM recorded spreads; FX spreads today are about the recorded ones; today's swap: long +2.11
points a night). Same yardstick as round 84 ($33 a trade; days lost = worst drop / $ a trading day).

## Works if (all four)
1. Stream alone: average R > 0 in each of 2017-22, 2023-24, 2025-26 (by exit date).
2. Double spread: average R > 0 over 2017-26.
3. Timing beats random: 1,000 sets of random long entries on USDJPY 1-hour bars (same number of trades, same holding
   times, same spread and swap) - the rule's 2017-26 average R beats at least 90% of them (so it is not just "USDJPY went
   up").
4. Added at $33 a trade to the 10 streams: days lost lower AND $ a day higher in BOTH 2023-24 and 2025-26.
Shown for information: the rule's monthly correlation with each stream; the 50 / 1.5 ATR version; the same 2.5 ATR rule
on the yen crosses (EURJPY, GBPJPY, AUDJPY, CADJPY, CHFJPY, NZDJPY from `data/adaptive/cross_trades.pkl`) - info only,
because the cross library was already looked at.
Then the $1,000 question as round 84. Tool: `tools/round88.py` -> `results/round88/results.txt`. Live bots NOT touched.

## Result (2026-12-03, `results/round88/results.txt`): does not work - real but too weak lately, makes the stretches longer
- Alone at $33: 2017-22 354 trades +0.250R (t 1.89) $41 a month; 2023-24 145 trades +0.079R $16; 2025-26 121 trades
  +0.027R $5 a month; double spread +0.110R over 2017-26; beats random long entries 95% (rule +0.167R vs random +0.012R).
  Tests 1-3 pass. Monthly correlation with the other streams -0.19 to +0.11 (truly independent).
- Added to the 10 streams: $16.0 / $14.6 / $13.6 a day (was $14.1 / $13.9 / $13.4) but days lost 84 / 47 / 92 (was
  69 / 40 / 80) - its own losing runs (31% wins) land in the system's bad stretches -> test 4 fails -> does not work.
- Info: the 50 / 1.5 ATR version holds better (+0.249 / +0.253 / +0.080R); the yen crosses with the same rule: none
  positive in all periods. $1,000: 11 streams ~$3.0-3.6 a day at a $300 worst drop (worse than 10 streams).
Status: FAILED (stays a watch item). Live bots NOT changed.
