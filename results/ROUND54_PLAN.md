# Round 54 plan (written 2026-12-01, before any result): nearby settings for the 2-hour crypto second leg

The 2-hour crypto second leg passed round 51 with one fixed setting (EMA24, band 2 ATR, add at +2 ATR, 3-ATR stop).
The pass mark also asks "nearby settings also work" (a real edge should not depend on one exact number). Own design,
no questions. BTCUSD + ETHUSD pooled, long only, 2-hour New-York-clock bars, today's XM costs and swaps.

## Settings (9 neighbours, one number changed at a time from the round 51 rule)
- add at +1.5 ATR / +3 ATR (instead of +2)
- second-leg stop 2 ATR / 4 ATR (instead of 3)
- EMA 16 / EMA 36 (instead of 24) for the middle line and ATR
- band 1.5 ATR / 2.5 ATR (instead of 2) for the base breakout
- exit: middle line on the second leg's own closes after an extra 1-ATR trail (exit when a close is more than 1 ATR below
  the highest close since entry, or the base exit, whichever first)

## Pass (robustness, all at today's costs)
Each neighbour: BUILD 2017-22 average > 0 with t >= 2.0, CHECK 2023-24 average > 0, EXAM 2025-26 average > 0.
The rule is "robust" if at least 7 of the 9 neighbours pass all three, and the median neighbour's $/month in each period
is at least half the round 51 rule's ($71 / $63 / $29).
Tool: `tools/round54.py` -> `results/round54/results.txt`.

## Result (2026-12-01, `results/round54/results.txt`): ROBUST - 9 of 9 neighbours pass all three periods
| Setting | 2017-22 $/mo | 2023-24 $/mo | 2025-26 $/mo |
|---|---|---|---|
| round 51 rule | +71 (t 4.13) | +63 | +29 |
| add +1.5 / +3 ATR | +76 / +62 | +63 / +60 | +13 / +27 |
| stop 2 / 4 ATR | +100 / +60 | +93 / +45 | +21 / +20 |
| EMA 16 / 36 | +47 / +101 | +22 / +101 | +4 / +38 |
| band 1.5 / 2.5 ATR | +83 / +66 | +66 / +27 | +21 / +22 |
| 1-ATR close trail exit | +14 | +13 | +6 |
- Median neighbour $66 / $60 / $21 a month vs the rule's $71 / $63 / $29 (needed at least half) -> robust.
- Faster settings (EMA 16, a tight trailing exit) earn much less: the edge is in holding the whole trend leg.
Status: PASS (robust). The 2-hour second leg is not a one-setting fluke. Live bots NOT changed.
