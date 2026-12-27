# Round 152: liquidity sweep + inverse fair value gap, target the opposite swing (written before any result)
User (2026-12-25): "what liquidity sweeps inverse fair value gap and target swing low or vice versa".
Before: TJR (round 149, sweep after 9:30 + 5m break or inverse gap + 1m entry, one a day) 0 pass; a 5m New York open video with an inverse gap (2023-26 only) failed. This general form is new.

## Rules (sell; mirrored for buys)
1. A candle trades above a level that no candle had passed since it was known: a swing high (3 candles each side) of the entry chart, of 1h or 4h, yesterday's high, or the Asia high (19:00-3:00 New York).
2. A bullish fair value gap (any size) from the 20 candles before the entry, first closed through downwards at most 12 candles after the sweep; that close is also back below the level. = inverse gap. One trade per sweep.
3. Entry: next open after that close (NOW), or a limit order at the gap's edge for the next 12 candles (RETEST; missed if the target or stop is reached first).
4. Stop: above the highest price since the sweep + 0.1 ATR (SWEEP), or the user's 1 ATR beyond the entry candle (ATR).
5. Target: nearest untaken swing low of the entry chart (SWING), of the next bigger chart 5m->1h, 15m->4h, 1h->4h (BIG), or 2R / 5R. Smallest reward taken: any / 1R / 2R. Out after 1 / 3 / 10 days (5m / 15m / 1h).
Entry charts 5m, 15m, 1h. Trend: any / with the 4h trend of the 20/50 / against it. Hours: all / 3-10 New York. Gold, 7 FX, BTC, ETH, US100, US500.
## How it is judged
- The same inverse gap entry with NO sweep asked (stop beyond the last 12 candles) is the control: does the sweep add anything?
- Pass = 100+ trades, up in 2015-22, 2023-24, 2025-26, at least $5 a month per $100 of drop at $750, neighbours (swing 2 / 5 candles) also up, and it beats 95% of random entries (same side, year and hours, same stop and target distance).
- Honest choice: best versions of 2015-22, then 2023-26. Second calculation with separate code. Compared with the 20/50 ($103,537, drop $7,241).

## Result (2026-12-25; `results/round152/read_*.txt`, `luck.txt`, `nb.txt`, `chance.txt`, `check.txt`)
About 38,700 versions on the 12 planned markets. **No proven winner; gold 0 of 3,235.**
- **The sweep does help the entry:** against the same inverse gap with no sweep, better in 50-76% of versions, +$27 a trade on gold, +$38 / +$41 on US100 / US500 (not on USDJPY). Not enough: average trade still gold -$55, FX -$123 to -$272, BTC -$99, ETH -$181, US100 -$8, US500 -$4.
- Gold 15m, all sweeps, target the swing low / high (1R or more): 3,695 trades, 36%, -$193,531. With the 4h trend and 3-10 New York: 506, 40%, -$3,817, drop $26,644. With the trend loses least (-$34 against -$75), swing target worst (-$69), 2R / 5R -$30.
- **5 versions through the money limits, all on US100 / US500 with the 4h trend, all beat random entries.** Neighbours (swing 2 / 5): 3 fail. US100 15m all sweeps to the next 4h swing (2,484 trades, 26%, $176,218, drop $28,524) falls to $93,907 / $78,090 and loses in 2023-24 or 2025-26.
- **2 meet every written check:** US100 1h, 4h swing swept, retest, 1 ATR stop, 5R (219 trades, 28%, $69,581, drop $10,715, 5.5 per $100); US500 15m, yesterday's low / high swept, 1 ATR stop, next 4h swing, 3-10 New York (102, 34%, $55,951, drop $9,258, 5.1).
- **Not taken as a pass (check added after seeing them):** with the edge set to zero and whole weeks given random signs, about 10 of 3,000 versions get through the money limits by luck on each index; 3 and 2 really did. The US100 rule loses on US500 (-$1,469); neither works on US30, US2000, GER40, UK100, EU50, JP225 (best $16,920). Best 50 of 2015-22: US100 $110,419, then $8,822; US500 $75,075, then -$12,368; gold $43,732, then -$18,639.
- Checks: own code from the raw US100 file, 11,836 candle-and-side checks, all the same for own-swing and daily sweeps with an inverse gap; stop and target the same in 338 of 342.
- WATCH: the two US100 / US500 rules. 20/50 rule and bots unchanged. Next is round 153.
