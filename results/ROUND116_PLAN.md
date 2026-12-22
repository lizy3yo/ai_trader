# Round 116 plan (written 2026-12-21, before any result of this round): every EMA crossover + buy / sell when a candle touches the EMA + every confluence

User: "how about an ema crossover all emas, and buy or sell when the candle hit that ema or more (add every confluences you have)".
Done before: round 99 (crosses 9/21, 12/26, 20/50, 50/200: FX 0, gold 0, crypto passes that add nothing), round 104 (EMA rejection candles, every EMA, 5m-1h: 0),
round 95 (1-minute ribbon retest: 0), round 103 (20 confluences mined over 437k trades: 0). New: all 78 EMA pairs, touch entries on 1h / 4h / daily, a 9-point confluence score.

## EMAs 5, 8, 9, 10, 13, 20, 21, 34, 50, 89, 100, 144, 200 (78 fast / slow pairs). Bars 1h / 4h / daily. Both sides. Entries at the next bar's open, minute-path stops.
Part 1 CROSS: fast crosses slow -> trade that way. Exit X = the cross back (3 ATR backup stop) or 2R = stop 1.5 ATR, target 2R (both capped at the cross back). 78 x 3 x 2 = 468 per group.
Part 2 TOUCH: pairs 8/21, 9/21, 20/50, 50/200 set the trend (fast above slow = buys only). A candle whose low reaches the fast (or the slow) EMA and closes back above it -> buy
(mirror for sells). Stop 1.5 or 3 ATR; exit 2R or RIDE (a close back beyond the slow EMA). Confluence score = how many of 9 agree: 10-vote analysis, EMA200 side, daily trend,
RSI14 vs 50, ADX14 >= 25, strong candle (closes in its top third the right way), near support / resistance (within 1.5 ATR of the 50-bar low / high), higher low / lower high
(last 10 bars vs the 20 before), London + New York hours (always yes for crypto). Needed: 0 (none), 4, 6 or 8. 4 x 2 x 3 x 4 x 2 x 2 = 384 per group.
Total (468 + 384) x 3 groups (FX / gold / crypto) = 2,556 tries; about 25-60 reach t >= 2 by luck, so the random and money tests decide.
## Pass
2017-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread; beats >= 90% of 20 runs with the entries moved to random bars (same side, stop, exit).
Then must add money to the bots we have (crypto Keltner, gold trend; FX against both) in all 3 periods at the same worst drop. Also reported: does a higher confluence score
make more per trade (family view). Tool `tools/round116.py` -> `results/round116/results.txt`.

## Result (2026-12-21, `results/round116/results.txt`): FAILED, nothing built
- **2,512 tries** (a few daily touch settings had no trades), **83 pass the first gate (all crypto), 4 also beat random entries, 0 add money** to the crypto Keltner bots in
  all three periods.
- **FX 0 of 1,128 positive in all periods** except 6 daily crosses that still lose overall: every setting loses $1.70-5.00 a trade. More confluence does not help (touch,
  4h: none $-1.79 / -2.66 / -2.90, all 8 needed $-3.78 / -1.67 / -5.03).
- **Gold 0 pass.** Losing or flat in 2017-22 (all crosses -$0.66 to -$1.53 a trade), profit only in the 2023-26 rally.
- **Crypto:** closest is 4h EMA 10/100 cross with the cross back as exit: $24 / $16.50 / $10.90 a trade, beats random 100 / 100 / 95%, alone $12.2 / $10.0 / $17.4 a week vs the
  Keltner bots' $14.0 / $17.8 / $4.4 at the same worst drop; together $20.2 / $16.1 / $17.7, so it misses only 2023-24 (by $1.7 a week). The 1h touch of the 8 EMA with ALL
  9 confluences needed is the only place confluence clearly helped, but it is small ($3-6 a trade). Watch list: 4h 10/100 cross (same buy-the-trend bet as Keltner).
