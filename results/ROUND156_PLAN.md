# Round 156 plan (written 2026-12-26, before any result): "FVG + liquidity + break of structure" clip
User sent a 26-second clip: "how about this?". The trader says a fair value gap alone, or a gap plus liquidity, is no trade; gap + liquidity + break of structure is. Two real charts and one drawing are shown, read frame by frame.
His sell: stop 9.619 = 0.229% (961.9 ticks), so price about 4,200 = almost surely gold; reward 2.8; candles about $2 tall, so a 1m to 5m chart.
## Rules (buy; sells mirrored), order as drawn
1. Fair value gap in an up leg: low of candle 3 above the high of candle 1 (at least 0.1 ATR).
2. Liquidity: price pulls back to a swing low (2 candles each side) that stays ABOVE the gap.
3. Break of structure: a candle closes above the highest high since the gap.
4. Price comes back, falls through that swing low and touches the gap for the first time (within 200 candles): buy limit at the gap's near edge.
5. Stop beyond the swing the leg started from (5 candles each side), 0.1 ATR further. Target 3R ("one to three").
**Literal version, fixed now:** steps 1-5, any hour, no trend filter, on 1m / 3m / 5m / 15m / 30m / 1h / 4h.
Variants: swing within 1 ATR of the gap / any; leg also broke the swing high before it / any; entry at the edge, the middle, or after a candle closes back out of the gap; stop at the start of the leg or beyond the gap; 1 / 2 / 3 / 5R; none or the user's 4h trend; all hours or 3-10 New York.
Controls = his two "nope" cases: first touch of a gap with no swing low before it, and with a swing low but no break. Does his filter help?
Gold first, then 7 FX, BTC, ETH, US100, US500 (5m to 4h). Minutes since 2015 where they exist, today's XM costs, $750 a trade, one at a time, out after 5 days (1m-5m), 10 (15m, 30m), 30 (1h, 4h).
Before results count: the engine must find his own gold sell (about 4,200, stop about 9.6, reached 2.8R) if our data covers it.
Pass = 100+ trades, up in 2015-22, 2023-24, 2025-26, $5+ a month per $100 of drop; then neighbours, random entries, luck, own-code check. Earlier: gaps alone (rounds 115, 151) and inverse gaps (152) failed; this exact order is new.

## Tougher checks (written after the gold table, before these were run)
His own trade is found exactly: gold 5m, 2026-09-24, sell 4,287.38 at 03:16 New York, stop above the 01:00 high, 3R reached. His exact setup: 0 passes on gold.
A CONTROL passes: gold 1h, gap + swing low within 1 ATR above it, NO close at a new high since, the leg broke the swing high before it, then price drops into the gap and a 1h candle closes back out of it within 10 candles (green, above the gap): buy, stop beyond the start of the leg, 1R, any hour, no trend filter: 229 trades, 64% wins, $43,523, drop $3,518.
It was found by looking, in the group meant to lose, so it must pass all of: A neighbours one at a time (target, distance to the gap, leg rule, gap size, swing sizes, waiting time, stop room, charts 30m / 45m / 90m / 2h): 70% up in all three periods. B 95% of random entries (side, year, stop size; and side, year, 4h trend). C 2x spread still up in all periods.
D luck over every gold version including controls. E own code. F other markets with the same rule. Any fail = watch only.

## Result (2026-12-26; `results/round156/*.txt`, `check.py`, `luck.py`, `luck2.py`, `own2.py`, `btc.py`, `tools/round156x.py`, `round156s.py`, `round156t.py`)
- **His own trade found:** gold 5m, sold 4,287.38 on 2026-09-24 at 3:16 PM Manila, 3R reached. The rules are his.
- **His setup (gap + liquidity + break): FAILED.** 18,887 versions with 100+ trades on 12 markets, 1,787 (9%) make money, 4 pass, all Ethereum 1h 5R (luck as good in 74% of worlds; $5,216 to $25,682 on Bitcoin). Literal on gold: 5m -$172,632 (5,267 trades, 26%), 1m -$4,682,928, 3m -$857,988, 15m +$68,584 (1,744, 28%, drop $31,822, 9 of 12 years), 30m -$48,401, 1h -$35,387, 4h +$18,644.
- Best gold: 15m, 4h trend, 3-10 New York, 3R: 670 trades, 30%, $71,088, drop $14,593 (3.4 per $100, needs 5), 7 of 12 years; beats 99% of random entries, but luck gives as good a best gold version in 94% of worlds. Weaker than the 20/50.
- His filter does help a little on 5m and 15m gold (gap only -$145 / -$68, full -$98 / -$15 a trade), not on 30m and 1h.
- **Control lead, gold 1h WITHOUT the break (1R): 234 trades, 64%, $44,259, drop $3,518, 29 of 33 neighbours, beats 100% of random entries, own code 182 of 182, 2x spread fine. NOT taken:** 1h candles that start 10 to 40 minutes later give -$9,567 to $4,387 (49% wins), charts 30m and 45m lose, luck gives as strong in 12% of worlds, 9 of the other 11 markets lose. Watch at most.
- **New test, shifted candles, on the rules in use:** crossover 1h makes money in all three periods at all 7 shifts ($22,359 to $49,260 against $54,322 in this rebuild). 20/50 15m also at all 5 shifts ($30,584 to $76,850, average $46,387, drop $11,527 to $16,164, against $106,279, drop $6,916). So both edges are real enough to survive, but the 20/50's $103,537 is a lucky-side number: plan on about half, and on double the drop.
- **WATCH, Bitcoin 1h: first return to a fair value gap with the user's 4h trend (his "nope" case),** limit at the gap's edge, stop beyond the start of the leg: 5R 382 trades, 30%, $112,122, drop $12,375; 2R 484, 42%, $65,640, $12,441. All periods up at all 5 shifts for both; beats 100% of random entries with the same trend, year and stop. Luck as strong in 19% of worlds; ETH 5R $87,046 but loses in 2023-24 and only equals random; gold $18,323; FX loses. Not yet checked: own code, neighbours, overlap with the 50 Line Bitcoin.
- A look-ahead in the gap-only control (start of the leg known up to 5 candles late) was found and fixed; the numbers above for Bitcoin and gold are after the fix.
- Nothing built, 20/50 unchanged. Next is round 157.
