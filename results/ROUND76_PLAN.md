# Round 76 plan (written 2026-12-03, before any result): nearby settings for the crypto "next wave" pass

Round 75's passing finalist (crypto, 3-hour bars, wave >= 5 ATR, shallow pullback 23.6-50%, 3-bar turn entry, stop
0.25 ATR under the pullback low, ride until a close below EMA21, long only) made $113 / $48 / $4 a month. Before it can
be called real it must survive nearby settings. Own design, no questions. BTCUSD + ETHUSD pooled, today's XM costs.

## Neighbours (11, one change at a time)
bar size 150 / 210 / 240 minutes; wave 4 / 6 ATR; pullback 23.6-61.8% / 14.6-50%; turn after a close above the last 2
/ 4 bars' highs; stop 0.1 / 0.5 ATR under the pullback low.
## Robust if
At least 8 of 11 neighbours have 2017-22 average > 0 with t >= 2.0 AND 2023-24 average > 0 AND 2025-26 average > 0,
and the median neighbour's $/month in each period is at least half the rule's ($113 / $48 / $4).
Tool: `tools/round76.py` -> `results/round76/results.txt`.

## Result (2026-12-03, `results/round76/results.txt`): NOT robust (7 of 11, needed 8)
| Setting | 2017-22 $/mo | 2023-24 $/mo | 2025-26 $/mo |
|---|---|---|---|
| round 75 rule (3-hour) | +113 (t 3.29) | +48 | +4 |
| 150 / 210 / 240-minute bars | +84 / +82 / +44 | +43 / +38 / +17 | +20 / **-21** / **-8** |
| wave 4 / 6 ATR | +90 / +86 | +32 / +47 | +10 / +16 |
| pullback 23.6-61.8% / 14.6-50% | +107 / +115 | +65 / +55 | **-5** / +5 |
| 2-bar / 4-bar turn | +125 / +80 | +33 / +35 | +11 / +7 |
| stop 0.1 / 0.5 ATR under the low | +124 / +98 | +53 / +44 | **-0** / +5 |
- 2017-22 and 2023-24 hold up in every neighbour (all positive, 2017-22 t 2.5-3.4), but 2025-26 sits around zero
  (-$21 to +$20 a month). Median neighbour $90 / $43 / $5.
- In plain words: buying the next wave after a pullback on crypto was a real edge until 2024 and has been roughly flat
  since. The 30-minute second leg (robust, $61 a month in 2025-26) is still the stronger way to catch crypto waves.
Status: FAILED robustness - not a bot candidate; watch. Live bots NOT changed.
