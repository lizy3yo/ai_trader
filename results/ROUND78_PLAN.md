# Round 78 plan (written 2026-12-03, before any result): is gold's "ribbon pullback, long, London / New York" a real family?

Round 77 (46,080 gold versions, chosen on 2017-22) had 0 pass, but its 2017-22 top list was one family: LONG, the
user's EMA ribbon (or the 4-hour fan) stacked, signals only 03:00-11:59 New York, 15- / 30-minute bars. Its one finalist
made $33 / $5 / $24 a month (failed the 2023-24 t). A single version can be luck; a family that holds across all its
settings is harder to fake. This round judges the whole family at once from round 77's saved grid
(`results/round77/grid_today.npz`, no re-selection). Own design, no questions. Today's XM costs; $ = R x $33.

## Families (all settings of wave 2 / 3 / 4 / 6 ATR x 5 pullback zones x turn 1 / 2 / 3 / 5 x 6 exits)
- F (the family): LONG, filter RIBBON or HTF, session ACTIVE, 15- or 30-minute bars - 1,920 versions.
- Controls: F without the filter (NONE, 960); F with session ALL (1,920); F mirrored to SHORT (1,920).
## Measures per period (2017-22 / 2023-24 / 2025-26)
Share of versions with a positive average; family $/month (mean over versions); t of the family's average monthly R.
Random timing: 20 versions drawn from F (seed 78, >= 30 trades in 2017-22) each get 200 random-timing draws in 2017-22
(same side / stop / target / hold, random day +-60 days, same clock) - this removes gold's long-run rise.
## The family is real if ALL hold
1. F's family $/month > 0 in all three periods; family t >= 2.0 in 2017-22 and >= 1.0 in 2023-24.
2. More than half of F's versions are positive in 2023-24 and in 2025-26.
3. F's share positive beats the no-filter control in 2023-24 and 2025-26 (the ribbon / fan filter adds something).
4. Median random-timing beat of the 20 sampled versions >= 90%.
If real: the next round picks ONE simple member on 2017-22 only for a bot candidate. Tool: `tools/round78.py` ->
`results/round78/results.txt`.

## Result (2026-12-03, `results/round78/results.txt`): NOT a real family (2 of 4 conditions)
| Family | 2017-22 | 2023-24 | 2025-26 |
|---|---|---|---|
| F: LONG, ribbon / 4h fan, London-NY, 15 / 30 min (1,920) | 72% positive, $8/mo, t 2.00 | **38%**, **-$1/mo** | 67%, $7/mo |
| no filter (960) | 50%, $2/mo | 25%, -$8/mo | 57%, $7/mo |
| all hours (1,920) | 51%, $2/mo | 44%, $0/mo | 90%, $29/mo |
| SHORT mirror (1,920) | 38%, -$1/mo | 37%, -$4/mo | 62%, $7/mo |
- The ribbon / fan filter and the London-NY hours do add something (beats no filter in every period; 20 sampled
  members beat random timing at a median 93% in 2017-22), but the family fell to -$1 a month in 2023-24 and only $7
  in 2025-26. Best exits SWING (staircase trail) $16 / $1 / $16 and measured move $9 / $2 / $10 a month.
Status: FAILED (conditions 1 and 2). Watch only. Live bots NOT changed.
