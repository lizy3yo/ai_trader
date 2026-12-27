# Round 143 plan (written 2026-12-25, before any result of this round): the user's "whole body" rule

User, on the page's examples: "in here body can get pass tho / the won 1 should not be / as the whole body is out in the 20 ema tho (this applies also in the 50 ema)".
Read as: a body may cross a line, but a body that is completely past it means the line did not hold.
Buy words (sells are the mirror). "Whole body past a line" = open and close both below it. Everything else as before (4h 200, 4h 20/50, closes 3-10 am New York, cross, moved away, next candle closes above the pullback candle's high, stop 1 ATR, 5R).
- **OLD:** pullback body at or below the 20; no body even partly below the 50 since the cross.
- **A, both lines (main reading):** the pullback candle's body crosses or touches the 20, and since price was last wholly above the 20 no candle had its whole body past it. The crossover ends only when a whole body is past the 50.
- **B, the pullback candle only:** as A, but earlier candles of the same pullback may have been wholly past the 20.
- **C, either line:** the pullback body crosses the 20 or the 50 (a second chance at the 50), not wholly between or past them; the crossover ends when a whole body is past the 50.
- To see which half matters: OLD with only the new 20 rule (**A20**), OLD with only the new 50 rule (**N50**).
March 2015 to November 2026, gold 15m, one trade at a time, $33 a trade, four periods (2015-16, 2017-22, 2023-24, 2025-26), and the 10m, 20m, 30m charts. Also the trades that A throws out of OLD.
**A replaces the rule if** it makes at least as much per $ of worst drop, makes money in all four periods and is not worse on the other charts together. Fewer than 60 trades = too few to say. The user decides on the wording first. Tool `tools/round143.py`.

## Result (2026-12-25; `results.txt`)
**The user's 20 half gives better trades, the 50 half gives worse ones. Together (A) they do not replace the rule.** Gold 15m, March 2015 to Nov 2026, $33 a trade.
| | Trades | Wins | $ a trade | $ a month (2015-16 / 17-22 / 23-24 / 25-26) | Worst drop | Years up |
|---|---|---|---|---|---|---|
| OLD (page and bot) | 182 | 30% | 25.7 | 33.2 (53 / 31 / 23 / 31) | $304 | 11 of 12 |
| A, the user's rule | 147 | 32% | 28.8 | 30.0 (42 / 40 / 15 / 2) | $399 | 10 |
| **A20, only the 20 half** | 97 | **36%** | **36.6** | 25.2 (36 / 27 / 22 / 14) | $305 | 9 |
| N50, only the 50 half | 317 | 26% | 17.2 | 38.6 (54 / 41 / 9 / 48) | $483 | 9 |
| B / C | 177 / 227 | 30% / 26% | 24.9 / 16.9 | 31.2 / 27.2 | $361 / $366 | 11 / 8 |
- OLD signals with a whole body past the 20: 120, 22% wins, $9 a trade. The others: 105, 35%, $35. New signals that the softer 50 lets in: 57, 21%, $8.
- A fails the plan's rule: less per $ of drop (7.5 against 10.9). It makes money in all four periods and is about even on the other charts.
- A20 is not confirmed on the other charts: 10m $2.7 a month (OLD $9.7), 20m $2.8 (OLD $6.0), 30m loses. Looks better per trade on 15m only, picked after seeing the data.
- Page and bot not changed; the wording was drawn for the user to confirm. Next is round 144.

**User decision 2026-12-25: stick with the OLD rule** for the page and the bot (the new rule loses opportunities). `months.py`, `compare.py`, `variants.py` added in `results/round143/`.

## On the page (2026-12-25)
The old rule's 182 trades split by where the pullback candle landed (`variants.py`, adds up to the page's table): crosses the 20: 86 trades, 35%, +$66,186; whole body between the lines: 52, 29%, +$26,996; wick at the 50, body held: 44, 23%, +$10,354 (at $750). Small groups, not used to drop a type. "Take it" now shows a won and a lost trade of each type for buys and sells (`pulltypes.py`), and "Profit by month" has a button for each type. Rebuild: variants.py, pulltypes.py, then `tools/dashboard_byhand.py`.

## Candle colour (2026-12-25, `colour.py`)
The entry candle's colour never mattered: all 225 signals that closed past the pullback candle had the right colour anyway. The pullback candle's colour does matter: allowing either colour gives 370 trades instead of 182, 24% wins instead of 30%, $4,773 instead of $4,676 at $33, and a worst drop of $700 instead of $304. Rule unchanged.

## Close past the wick or only the body (2026-12-25, `body.py`; user: "did we also test the body also?")
Body only: 254 trades, 25% wins, +$83,931 at $750, drop $10,523, against the wick rule's 182, 30%, +$103,537, $7,241. The 136 extra signals (past the body, not the wick) win 17% and earn about $0. Also a bigger drop on 10m, 20m and 30m. Keep the wick.

## Softer 50 by month (2026-12-25, `soft50.py`; user: "can we try the body past the 50 is okay but it should not like the whole body")
N50 at $750: 317 trades, 26% wins, +$119,430 ($847 a month), drop $11,550, losing years 2015, 2019, 2023, 13 months without a trade; old rule 182, 30%, +$103,537 ($734), $7,241, one losing year, 33 quiet months. The 184 extra signals average $72 (old signals $465) and lose in two of the four periods. Where the pullback candle itself crossed the 50: 89, 17%, -$43. An earlier candle: 95, 21%, +$179. At the same drop (about $470 risk) it makes about $75,000. Not better per $ of drop; rule unchanged.

**User decision 2026-12-25: keep the current rule** (no body past the 50, close past the wick, red pullback for buys and green for sells).
