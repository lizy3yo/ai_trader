# Round 55 plan (written 2026-12-01, before any result): is the 30-minute crypto second leg robust?

Round 53 passed the crypto second leg on 30-minute bars ($108 / $53 / $61 a month at $33 a trade, median hold 11 hours) -
the closest thing to day trading found so far. Before calling it solid it must survive nearby settings and nearby bar
sizes (a real edge should not depend on one exact number). Own design, no questions. BTCUSD + ETHUSD pooled, long only,
New-York-clock bars, today's XM costs and swaps.

## Settings (11 neighbours, one thing changed at a time from the round 53 30-minute rule)
- bar size 15 minutes / 45 minutes (instead of 30)
- add at +1.5 ATR / +3 ATR (instead of +2)
- second-leg stop 2 ATR / 4 ATR (instead of 3)
- EMA 16 / EMA 36 (instead of 24) for the middle line and ATR
- band 1.5 ATR / 2.5 ATR (instead of 2)
- bars on the UTC clock instead of New York (same 30 minutes, different day split - checks the day boundary does not matter;
  for 30-minute bars the boundaries are the same, so this one uses 30-minute bars shifted by 15 minutes)

## Pass (robustness, all at today's costs)
Each neighbour: BUILD 2017-22 average > 0 with t >= 2.0, CHECK 2023-24 average > 0, EXAM 2025-26 average > 0.
The rule is "robust" if at least 8 of the 11 neighbours pass all three, and the median neighbour's $/month in each period
is at least half the round 53 rule's ($108 / $53 / $61). The 15-minute neighbour is also run at 1.5 x spread (shown only).
Tool: `tools/round55.py` -> `results/round55/results.txt`.

## Result (2026-12-01, `results/round55/results.txt`): ROBUST - 10 of 11 neighbours pass all three periods
| Setting | 2017-22 $/mo | 2023-24 $/mo | 2025-26 $/mo |
|---|---|---|---|
| round 53 rule (30-minute) | +108 (t 3.83) | +53 | +61 |
| 15-minute bars | +70 (t 2.07) | +21 | **-64 (fails)** |
| 45-minute bars | +99 (t 4.59) | +51 | +58 |
| add +1.5 / +3 ATR | +123 / +91 | +56 / +33 | +56 / +80 |
| stop 2 / 4 ATR | +143 / +89 | +58 / +49 | +104 / +47 |
| EMA 16 / 36 | +65 / +163 | +40 / +60 | +26 / +49 |
| band 1.5 / 2.5 ATR | +132 / +88 | +66 / +38 | +44 / +67 |
| bars shifted 15 minutes | +110 | +38 | +75 |
- Median neighbour $99 / $49 / $56 a month vs the rule's $108 / $53 / $61 -> robust.
- 30 minutes is about the fastest it goes: on 15-minute bars XM's crypto spread eats it (2025-26 -$64 a month; at 1.5 x
  spread -0.18R).
Status: PASS (robust). The 30-minute crypto second leg is a solid demo-bot candidate (needs the user's go-ahead).
Live bots NOT changed.
