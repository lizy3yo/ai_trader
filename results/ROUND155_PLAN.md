# Round 155 plan (written 2026-12-26, before any result): the "drunk trader, $10,000 a day" clip
User sent a 35-second clip: "check on this video for the strategy". No chart and no trade is shown, only spoken rules (captions read frame by frame):
4h gives the bias; the 30m must go the other way (4h up, 30m down); wait for supply / demand to be hit; 5m structure shift; watch the tape, need absorption or exhaustion; target VWAP; put a whole $1,000 account in.
**Not said, so filled in by us:** market, hours, how the bias is read, what a zone is, the stop, the smallest reward for the risk. Real tape (exchange orders) does not exist for XM gold: tick volume stands in for it.
Parts tested before (zones rounds 100, 118, 151; structure shift 94; VWAP 33, 153), never this combination.
## Rules (buy; sells mirrored)
- 4h: S = last two swing highs and lows rising; E = the user's trend (close above 200 EMA, 20 above 50). Controls: none, against.
- 30m at the touch: S = last two swings falling; E = 20 EMA below 50. Control: none.
- Demand: last opposite candle before a move of 1.5 ATR within 3 candles (SD), or the same and it breaks the last swing (SDb); zones of 30m, 1h, 4h, or any of them; first touch only, alive 200 candles.
- 5m shift: within 36 candles of the touch a 5m candle closes above the last confirmed 5m swing high (2 each side), no 5m close below the zone before. Buy at the next open.
- Tape: absorption = after the touch a 5m candle with 1.5x the average volume, body at most 40% of its range, close in the upper half; exhaustion = the lowest candle has under 0.8x average volume. None / A / X / A or X.
- Hours New York: all, 3-10, 9:30-12. Stop: A low since the touch, B also below the zone; both 0.25 ATR(5m) further, at least 1 ATR(5m).
- Exit: day VWAP fixed at entry, day VWAP moving, week VWAP fixed (each: any distance, or at least 1R away); 1.5R / 2R / 3R. Day VWAP trades close 16:55 New York, the others after 5 days. One trade at a time.
## Costs and judging
Minutes since 2015 where they exist, today's XM costs, $750 a trade. **Literal version, fixed now: S / S / any SD / A or X / all hours / stop A / fixed day VWAP, any distance.**
Pass = 100+ trades, up in 2015-22, 2023-24 and 2025-26, $5+ a month per $100 of drop; then neighbours, 95% of random entries with the same stops, more passes than luck, own-code check. Gold first, then the same versions on 7 FX, BTC, ETH (US100, US500 as information, since tape traders use them).

## Result (2026-12-26; `results/round155/*.txt`, `luck.py`, `check.py`)
12 markets, 6,912 video versions each; 5,500 have 100+ trades, 688 (13%) make money, **0 pass**.
- **Literal version, gold: 86 trades in 12 years, 56% wins, -$767 at $750, drop $5,626.** Only 2 of 12 markets make money with it (EURUSD $3,592, GBPUSD $545); worst USDCHF -$33,394.
- Gold: 443 versions with 100+ trades, 22% up, middle one -$49 a trade. The wins are smaller than the losses: the VWAP is only 0.88 of the risk away (middle), so 56% wins is not enough.
- Best gold version: the user's 4h trend, 30m swings falling, zone that broke the last swing, no tape, 3-10 New York, stop at the low, 2R: 110 trades, 45%, $23,329 ($165 a month), drop $4,906, up in all three periods ($14,903 / 428 / 7,999), but $3.4 a month per $100 of drop (needs 5), 7 of 12 years up. As good a best version in 70% of random worlds; the same rule loses on 9 of the other 11 markets. Weaker than the 20/50 ($103,537, drop $7,241) -> not taken.
- Tape stand-in (tick volume): gold trades without it average -$55, with it -$30 (absorption), exhaustion 17 trades only. Real exchange orders were not tested.
- Checks: own code finds 517 of 517 gold signals 2023-01 to 2024-06, VWAP 120 of 120, 117 of 120 the same winner or loser (the check used a flat spread). The 2 US100 control versions that pass are not the video's rules (of about 33,000 control versions): ignored.
- Decision: FAILED, nothing built, 20/50 unchanged. Next is round 156.
