# Round 151: the user's own 20/50 entry, used on zones (written before any result)
User (2026-12-25): "are you just giving entry in the support and resistance? we can apply how we enter tho in the zones, same in the fib retracement or the zones".
Rounds 100, 102, 118 used other entries (buy at the level, engulfing, close beyond the previous body), never this exact one.

## Entry (buy; mirrored for sells), everything except the zone is the 20/50 rule
4h close above the 4h 200 EMA and 4h 20 above 50; a whole body above the zone first; a RED candle whose body reaches the zone; no body, even partly, below the
zone since then; the very next candle is green and closes past the red candle's wick; stop 1 ATR(14) beyond the entry candle; out on a 4h close beyond the 200 or after 30 days; one trade at a time.
## Zones (each known only when its last candle has closed), on 15m / 1h / 4h candles, alive for 200 candles of that size
- SRs swing low as support; SRf broken swing high, now support; SR3 level touched by 3 swings. Swing = 3 candles each side. Zone = level +- 0.25 ATR.
- DAY / WEEK / ASIA (19:00-3:00 New York) high and low; ROUND numbers. Zone = level +- 0.25 ATR(1h).
- FIB of the last leg of 3 ATR or more: 38.2-50, 50-61.8, 61.8-78.6 (1h, 4h).
- SD last opposite candle before a move of 1.5 ATR within 3 candles; SDb the same and it breaks the last swing (order block with break of structure).
- FVG three-candle gap of at least 0.25 ATR. ANY = any of them, TWO = two or more different kinds at once.
## Settings
Entry candle 15m / 30m / 1h; every visit / first visit only; hours 3-10 New York / all day; also with the 15m-style 20 above 50 on the entry chart or without; target 2R / 3R / 5R.
Gold first (the user trades gold), then the same versions unchanged on 7 FX, BTC, ETH, US100, US500.
## How it is judged
- **Does the zone add anything?** Against the SAME candle entry with no zone at all (same hours, trend, target, side): 1,000 random picks of the same number of trades.
- Pass = 100+ trades, up in 2015-22, 2023-24 and 2025-26, beats 95% of the random picks, at least $5 a month per $100 of drop at $750, neighbours (zone width 0.15 / 0.4 ATR) also up.
- Honest choice: best versions of 2015-22, then 2023-26. Compared with the plain 20/50 ($103,537, drop $7,241).
- Also: 20/50 trades that happen inside a zone against those that do not.

## Result (2026-12-25; `results/round151/read_*.txt`, `lead.txt`, `btc.txt`, `check.txt`)
About 33,700 versions on 12 markets. **No zone works on gold (0 of 2,829), and a zone does not improve the entry.**
- Gold: the same candle entry with no zone asked for averages +$10 a trade; with a zone -$10. Same year and side, zones are $13 a trade WORSE and help in only 45% of versions. By kind, average trade: Asia -$114, Fib 61.8-78.6 -$68, swing S/R -$1 to -$22, FVG -$15, yesterday $0, supply / demand +$7 (15m-4h), last week +$55, Fib 38-50 +$45 (none passes).
- Exactly the 20/50 settings (15m, 3-10 New York, 5R), zone instead of the 20/50: S/R 1,280 trades, 17%, -$28,901, drop $108,552; supply / demand 495, 19%, $33,305, $25,730; Fib 716, 19%, $47,619, $57,920; FVG 1,126, 17%, -$17,664, $88,036; none beats 95% of random picks. The 20/50: 182, 30%, $103,537, $7,241.
- 20/50 trades inside any zone: 164, 29%, $526 each; outside: 18, 39%, $959 each. Inside supply / demand 27 trades, 41%, $1,043 each (chance alone about 1 in 7): too few to use.
- Other 10 markets apart from Bitcoin: 0 through the money limits; FX averages -$86 to -$174 a trade.
- **Bitcoin 1h: 15 through the money limits; 3 also meet the luck and neighbour checks of the plan** (swing-low support on 1h, 2R, 3-10 New York: 182 trades, 42%, $34,849, drop $5,513; two supply / demand ones that made only $301 and $2,976 in 2025-26). Not taken as a pass: 3 of about 33,700 tries, the same rule fails on Ethereum in 2023-26, and on Bitcoin at 15m and 30m; the same entry with no zone made more ($150,572, the known Bitcoin trend). Watch only.
- Checks: engine gives the 20/50 back exactly (182, $103,537); FVG, yesterday and Fib 50-61.8 zones recalculated candle by candle with other code, 690 of 690 entries the same each.
- Decision: 20/50 rule and bot unchanged. Next is round 152.

## Follow-up, same day: "does the 20/50 also work in any major pairs?" (`majors.txt`)
Exact rule, 15m, 3-10 New York, 5R, $750: GBPUSD 136 trades, 19%, $10,394, drop $13,881, 5 of 12 years up; AUDUSD -$6,096; USDJPY -$7,393; USDCHF -$14,689; NZDUSD -$15,081; USDCAD -$20,714; EURUSD -$47,611. 30m, 1h and all day: 6 of the 35 other versions make money, best USDCAD 1h all day $14,754 (drop $13,771). 0 of 42 up in all three periods. Gold only.
