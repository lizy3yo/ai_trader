# Round 123 plan (written 2026-12-24, before the full test): 20/50 EMA zone as support, red body in the zone, engulfing entry

User: "the 20/50 can act as a support right the crossover ... only trade if the whole body of a pullback didnt cross that -- and only trade the close above green candle engulfing", then, about a drawn trade:
"why did you buy in here when the body of the red candle didnt even touch it". Corrected drawing agreed ("Yes, test it").
Seen before this plan, while drawing: the last six gold 1h buys of the corrected rule, one of them reached 2R (and 96 such buys exist in all). Nothing else.

## The rule (buys; sells mirrored). Closed bars only
1. 4h trend: the last closed 4h candle is above the 4h 200 EMA (P200). Also P200X (and the 4h 20 above the 50) and NONE.
2. The 20 EMA crosses above the 50 on the entry chart. Zone = between the two lines. Price then has at least one whole body above the 20.
3. The setup lives while the 20 stays above the 50 and every body (open and close) stays above the 50. One body beyond the 50 ends it until the next crossover.
4. Red candle whose body reaches the 20 EMA (body low <= 20 EMA, >= 50 EMA) = BODY. Loose version: only its wick has to reach the 20 = WICK.
5. The very next candle is green, engulfs the red body (close >= its open, open <= its close + 0.05 ATR for tick gaps) and closes above its high = ENG+CL. Also ENG only and CL only (green close above the high).
6. Every such pullback of a crossover (ALL) or only the first (FIRST). Entry at the next bar's open, the 4h trend must hold.
7. Stop: LOW1 = entry candle low - 1 ATR(14) (the user's) / ATR2 = 2 ATR. 8. Exit: 1R / 2R / 3R / 5R / HOLD (4h trend filter breaks) / BREAK (a candle closes beyond the 50 on the entry chart). Every exit also ends
   when the 4h filter breaks. 30-day cap. One trade at a time per market.
Charts 5m / 15m / 30m / 1h / 4h. Lines: 20/50, 13/50, 21/50, 10/50, 20/34, 20/89, 21/89, 34/89, 8/21, 9/21, 10/20, 5/20, 50/100, 50/200 (14).
14 x 12 (touch x candle x which) x 5 x 3 x 2 x 6 = 30,240 tries per group (FX, gold, crypto), 90,720 in all.
**Main question: 20/50, BODY, ENG+CL, ALL, P200, LOW1**, each chart and exit.
## Pass
As round 122: gate (2017-22 n >= 100, > 0, t >= 2; both later periods > 0; all > 0 at 1.5x spread), beats >= 90% of 200 random runs per period (random bars, same chart, 4h trend and side, stop and exit), >= 60% good
neighbours, adds money to our bots in all periods. Luck count, by-hand numbers as before. A main-rule setting with fewer than 100 trades cannot pass; it is shown anyway.
Checks: trades vs the plain minute engine, signals and exits vs plain loops, and the agreed drawn trade (gold, buy 2026-02-20 00:00 New York at about 5,000) must be in the list and the wrong one must not.
Tool `tools/round123.py` -> `results/round123/results.txt`.

## Result (2026-12-24): 0 pass, nothing built. Best version of the user's crossover ideas is Bitcoin + Ethereum 1h, held (WATCH, not proven)
(`results/round123/results.txt`, `check.txt`, `exact.txt`)
- Checks (gold, EURUSD, BTCUSD): 3,600 trades and 105,092 signals against plain versions, 0 different; the agreed drawn trade is in the list, the wrong one is not.
- **The user's exact rule (20/50, BODY, ENG+CL, ALL, P200, LOW1): 0 of 30 settings per group through the gate.** Average of exits, $ a trade: FX 5m $-12.78 / -13.78 / -15.16, 1h $-3.72 / -3.22 / -5.99 (0 of 30
  positive in all periods); gold 5m $-2.92 / -6.88 / -1.49, 1h $-0.46 / -0.42 / +10.98, 4h only 49 trades or fewer; crypto 5m $-2.52 / -7.62 / -11.39, 30m $+4.22 / +3.31 / +5.55, 1h $+10.84 / +14.72 / +7.88.
- Exact rule at $33 a trade, a month: gold 1h 2R $+5 / +5 / -5 (36% wins, 11 losses in a row, drop $714), 5R $+3 / +21 / +20 (21%, 13, $701); crypto 1h 2R $+22 / -11 / +4 (36%, 13, $987);
  **crypto 1h HOLD $+89 / +192 / +127 (12% wins, 20 losses in a row, 2.8 trades a month, worst drop $1,739, worst month $-219, best $+4,226)**, t 1.7 (needs 2); without the best 5 trades of each period every period loses.
- The body rule against a wick touch (1h, average of exits): crypto $+10.84 / +14.72 / +7.88 vs +9.37 / +8.90 / +1.91 (body better), gold and FX mixed. First pullback only vs all: no clear gain.
- Whole grid: gate FX 0, gold 20 (0 beat random), crypto 844 -> 22 beat random (luck about 8), all 22 with good neighbours, all HOLD-type; the 20 strongest tried with the Keltner bots, **0 add money**. By hand: none.
  Reading: holding a crypto trend works with many entries; the zone + engulfing entry is one more door into the trend our bots already ride.
