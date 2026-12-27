# Round 121 plan (written 2026-12-24, before any result of this round): the user's full strategy - crossover, then the pullback into each EMA line

User: stop "2x atr or below the low of the entry of the candle and then + 1 atr"; take profit "1:1 or 1:2 anything or it can be more as long as it isnt invalidated"; "the crossover ... can be combined";
"in the crossover right and a pullback goes into each line". Shown to the user as a drawing + rules; answer: "yes test it". (An earlier draft that bought the cross itself was replaced before any run.)

## The rules (buys; sells mirrored). Closed bars only
1. 4h trend: higher high + higher low (round 119's structure) AND T20 = 20 EMA above 50 / T8 = 8 above 13 above 21 / TB = both.
2. Crossover on the entry chart (15m or 1h): the EMAs of the set line up, fastest on top. Sets: all 78 pairs of 5,8,9,10,13,20,21,34,50,89,100,144,200; the 8/13/21 stack; combined = 8/13/21 together with
   20/50, 21/50, 50/100 or 50/200. The crossover stays valid until the two slowest EMAs of the set cross back.
3. Pullback into a line: a bar touches the EMA line while the bar before was fully above it, after the crossover bar. Every line of the set is its own setting (78 x 2 + 3 + 19 = 178 lines); every fresh touch counts.
4. Candle on the touch bar or the next 5 bars, closing above the line: none (just the close above) / COLOR / CLOSE (above the last candle's high) / ENGULF.
5. POC: no / yes = the line is within 0.5 x ATR (4h) of the volume profile POC of the last 4h breakout leg (round 120's leg and profile, as known when the touch bar opens; price not below the leg's low since).
6. Stop: ATR2 = 2 x ATR(14) of the entry chart / LOW1 = the entry candle's low - 1 x ATR (at least 0.5 ATR from the entry).
7. Take profit 1R / 2R / 3R / 5R / HOLD. Every trade also closes when invalidated: a 4h candle closes below the last confirmed swing low, or on the 4h the 20 EMA is under the 50 (T20, TB) or the 8 under
   the 21 (T8). 30-day cap. Entry at the next bar's open. One trade at a time per market.
Tries per group: 178 lines x 4 candles x 2 charts x 3 trends x 2 POC x 2 stops x 5 exits = 85,440; three groups 256,320.
Main question (the user's strategy): T20 and TB, sets 8/13/21, 20/50 and 8/13/21 + 20/50, any line, COLOR / CLOSE / ENGULF.
## Pass
Gate as always (2017-22 n >= 100, > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread). Then beats >= 90% of 200 random runs per period (random bars in the same 4h trend state, same market,
side, stop and exit). Then neighbours: >= 60% of the settings that differ in one item (candle, chart, trend, POC, stop, next exit, a neighbouring EMA pair or another line of the set) positive in all
periods. Then adds money to our bots at the same worst drop in all periods. With 256,320 tries many pass by luck, so a luck count: the same grid with random entries (normal approximation), how many
pass gate + random. By-hand numbers (round 120: win >= 40%, <= 10 losses in a row, <= 10 trades a month, worst drop < $825 at $33 a trade) for survivors and the user's strategy.
Checks: fast engine vs the plain minute engine; signals and invalidation rebuilt with plain loops that only see closed bars; POC rebuilt from raw minutes.
Tool `tools/round121.py` -> `results/round121/results.txt`.

## Result (2026-12-24): 0 of 256,320 pass every check, nothing built (`results/round121/results.txt`, `check.txt`, `closer.txt`)
- Checks (gold, EURUSD, BTCUSD): 1,440 trades, 43,822 signals and 2,463 POC levels against plain slow versions, 0 different.
- **FX: 2 of 85,440 settings positive in all periods, 0 gate passes**; the average trade loses $7.49 / 8.17 / 9.17. None of the 2,400 settings with the user's own crossovers is positive in all periods.
- **Gold: 0 gate passes** (random entries would give about 461), 11,702 positive in all periods. Average trade $-1.64 / +3.26 / +3.15.
- **Crypto: 1,146 gate passes (random entries 709), 18 beat random (luck alone: about 24), 4 with good neighbours, 0 add money to the Keltner bots.** The four are nearly one setup: 1h, 9 over 20/21 crossover, pullback
  into the 9, green candle, POC near, 2 ATR stop, 3R: $+10 to +13 / +5 to +6 / +6 to +7 a trade, $17-26 a month, 33-34% wins, 9-10 losses in a row, worst drop $419-459. One of them is $13.54 vs 14.01 a week
  in 2017-22 when added to the bots and better in the other two periods: a near miss -> WATCH.
- What mattered: HOLD until invalidated beats every fixed target on gold ($-0.02 / +14.57 / +8.53 vs 1R $-2.33 / +0.12 / +0.10) and crypto ($+28.24 / +0.22 / -1.11 vs $-3.32 / -7.76 / -5.22). The two stops
  are about equal. Candles change $1-3 a trade. The POC does not help steadily (gold 2017-22 $-6.92 with, $-0.61 without). The 1h chart beats 15m everywhere.
- **Closest to the user's strategy (picked after seeing all periods, so flattered):** gold 1h, 4h 20/50 + structure, 8/13/21 crossover, pullback into the 8, green candle, stop = candle low - 1 ATR, HOLD:
  $+11.49 / +12.08 / +19.44 a trade = $42 / 50 / 67 a month, 23% wins, 15 losses in a row, worst drop $628, worst month $-233, best $+1,235; t only 1.4 in 2017-22, beats random 94 / 56 / 80%, $1,164 of
  $5,799 left without the best 5 trades -> WATCH. By hand: fails (win rate and losing run).

## Part 2 plan (written 2026-12-24, before its results): crossover, then the candle, no pullback
User: "crossover and then the engulfing candle or close above". Round 120 part B had this with another stop and only 2R / ride. Same as above, but rule 3 (the pullback into a line) is dropped: the signal is the
bar where the EMAs line up, and the candle (none / COLOR / CLOSE / ENGULF) comes on that bar or the next 5 bars with the EMAs still lined up. "POC" = the fastest EMA within 0.5 ATR (4h) of the POC at the cross.
83 crossovers x 4 candles x 2 charts x 3 trends x 2 POC x 2 stops x 5 exits = 39,840 per group, 119,520 in all. Same pass rules and checks. `python tools/round121.py cross` -> `results/round121/cross/`.

## Part 2 result (2026-12-24): 0 of 119,520 pass every check (`results/round121/cross/results.txt`, `check.txt`)
- Check: 10,034 signals against a plain loop (gold, BTCUSD), 0 different.
- FX 0 gate ($-8.17 / -9.45 / -10.17 a trade). Gold 0 gate ($-1.89 / +0.69 / -1.02). Crypto 232 gate (random entries 137) -> 1 beats random (luck alone about 6) -> 0 good neighbours.
- Candles, all settings, $ a trade: gold none $-1.87 / +0.28 / -1.42, CLOSE $-2.16 / +0.69 / -1.41, ENGULF $-0.90 / +1.65 / +1.00; crypto none $+2.21 / -8.65 / -5.95, CLOSE $+3.07 / -8.05 / -5.59,
  ENGULF $+2.52 / -8.82 / -4.11; FX all $-7.7 to $-11.4. Engulfing is worth $1-2.4 a trade on gold, about nothing steady elsewhere.
- The user's best versions, picked after seeing all periods: gold 15m 8/13/21 + engulfing, 4h 20/50, 2 ATR, hold: $34 / 121 / 51 a month, 12% wins, 26 losses in a row, worst drop $1,722; crypto 1h 8/13/21 +
  close above, 4h both, 2 ATR, hold: $163 / 111 / 35 a month, 22% wins, 31 losses in a row, worst drop $2,088. Not proven. The pullback into the 8 on gold (part 1) has a much smaller worst drop ($628).
