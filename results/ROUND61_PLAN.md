# Round 61 plan (written 2026-12-01, before any result): managing the 30-minute crypto second leg once it is open

The 30-minute second leg (round 53, robust in round 55) exits when its 30-minute base trade ends (a 30-minute close
below EMA24). That is a short leash for a crypto trend. Three ways to manage the SAME entries (paired test: only the
exit / stop changes). Own design, no questions. BTCUSD + ETHUSD, today's XM costs and swaps, New-York-clock bars.

## Variants (3), same entries and the same initial 3-ATR (30-minute) stop; 1R = that stop
- HOLD-2H: exit at the next open after a 2-hour close below the 2-hour EMA24 (the trend on a slower clock), or the stop.
- HOLD-4H: exit at the next open after a 4-hour close below the 4-hour EMA24 (the live bots' exit), or the stop.
- BREAKEVEN: base exit as round 53, but once the bid reaches entry + 1R the stop moves to the entry price.
(Round 54 already showed a tight close trail is worse on the 2-hour leg.)

## Pass (each variant) - paired, in BOTH 2023-24 and 2025-26
1. Average R higher than the round 53 exit on the same entries.
2. $/month at equal worst drop (variant $/month x base drop / variant drop) >= the round 53 exit's $/month.
3. Step 1 also holds at 1.5 x today's spread.
And 2017-22 average R must not be lower than the round 53 exit's (no overfitting to recent years).
Tool: `tools/round61.py` -> `results/round61/results.txt`.

## Result (2026-12-01, `results/round61/results.txt`): 0 of 3 fair versions pass - keep the round 53 exit
| Variant | 2017-22 $/mo | 2023-24 $/mo | 2025-26 $/mo | 2025-26 worst drop | median hold |
|---|---|---|---|---|---|
| round 53 exit (reference) | +108 | +53 | +61 | -$871 | 10-12 h |
| HOLD-2H, one position per coin | +221 | +89 | **+60** | -$1,075 | 16-30 h |
| HOLD-4H, one position per coin | +276 | +135 | +66 | -$1,365 | 15-30 h |
| BREAKEVEN stop at +1R | +98 | +48 | +66 | -$829 | 9-12 h |
- Correction during the round: the first run of HOLD-2H / HOLD-4H let a new entry open while the previous slow-exit
  trade was still open (212 / 335 of 1,187 entries overlapped = doubling up). Those overlapping versions looked much
  better (HOLD-2H $290 / $134 / $105 a month) but that is extra exposure, not a better exit. Added one-position-per-coin
  versions (`-1POS`) and judged those.
- Fair result: holding longer earns more in 2017-24 but not in 2025-26 and the drops grow; at equal drop it is worse
  ($48 vs $61 in 2025-26). Break-even stop: tiny smoothing, slightly less money before 2025. Neither beats the plain exit.
Status: FAILED (0 of 3). The round 53 exit stays. Live bots NOT changed.
