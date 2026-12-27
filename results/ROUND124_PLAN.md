# Round 124 plan (written 2026-12-24, before any result): the three by-hand setups with tighter stops, fixed targets and faster charts

User: "why 3x atr 2x atr only and if possible the low of the lowest wick or body and the target can be 1:1 1:2 and so on / tell me if this will work / also do the 5 15 1h".

## Setups (buys only, gold + BTC + ETH, Manila hours: no action midnight-6am; gold also only 09-23h server time, as in the by-hand set of round 120)
- BREAK: a candle closes above the highest high of the last 360 candles and above the 400 EMA (original: gold, 1h).
- KELT: a candle closes above 24 EMA + 2 x ATR(24), coming from below it (original: BTC, ETH, 4h).
- SAME = the same rule read on the 5m / 15m / 1h / 4h chart itself. BIG = the level of the original chart (3-week high on 1h, Keltner band on 4h, last closed candle), but the trigger is the first 5m / 15m (KELT: also 1h)
  close above it, and ATR and lows for the stop come from that small chart. 13 setups per market; every setup is tried on all three markets.
- With and without the 4h 200 EMA (P200).
- Night signals: 4h chart = acted on at the first awake close if still above the EMA (as before); faster charts = skipped.
## Stops
3 ATR (original) / 2 ATR / lowest wick of the last 3, 10, 20 candles / lowest body of the last 3, 10, 20 candles. At least 0.5 ATR away. ATR = ATR(14) for BREAK, ATR(24) for KELT, of the trigger chart.
## Exits
1:1, 1:1.5, 1:2, 1:3, 1:5, and the original (BREAK: 5 ATR target of the original chart, SAME: of its own chart; KELT: a candle of the original chart, SAME: of its own chart, closes under its 24 EMA while awake).
13 x 2 x 8 x 6 = 1,248 per market group (gold; crypto = BTC + ETH together), 2,496 tries.
## Questions and pass
1. Head to head on the original setups: does 2 ATR or the lowest wick / body, or a fixed target, beat 3 ATR + original exit in $ a month at the same $33 risk, in all three periods?
2. New pass: gate (2017-22 n >= 60, > 0, t >= 2; both later periods > 0; all > 0 at 1.5x spread), beats >= 90% of random (random awake candles above the same EMA, same filter, stop and exit), >= 60% good neighbours (one step in
   stop, exit, chart, filter). By hand: win >= 40%, <= 10 losses in a row, <= 10 trades a month, worst drop < $825. To replace an original it must also earn more than the original in all three periods.
Checks: the originals must come out trade for trade as in `results/round120/human.py`; the fast engine against the plain minute engine. Tool `tools/round124.py` -> `results/round124/results.txt`.

## Tougher checks (written 2026-12-24, after the main run, before these checks were run)
Main candidate: BTC + ETH original 4h Keltner with a 2 ATR stop in place of 3 ATR (the user named 2 ATR before the test). Second: the same with the 5m trigger (KELT BIG 5m, 3 ATR of the 5m chart). Rebuilt on round 120's own code.
A. Stops 1.5 / 1.75 / 2 / 2.25 / 2.5 / 3 / 3.5 ATR: 1.75 to 2.5 all positive in all periods and all earning more than 3 ATR in at least two periods.
B. BTC and ETH each positive in all periods and each at least as good as their 3 ATR version in all periods.
C. Positive in all periods at 2x spread, and when filled one candle (4h) late.
D. Every period positive without its two best trades.
E. Beats >= 90% of random against every awake 4h candle above the 24 EMA (not a sample).
F. More money at the same worst drop: average $ a month / worst drop of 2 ATR >= that of 3 ATR, over all years and in at least two of three periods.
Also shown: always awake (the bots), the three setups together with gold on 3 ATR or 2 ATR.

## Result (2026-12-24): the 2 ATR stop works with the original exits (more money, bigger drop); fixed targets and faster charts do not help
(`results/round124/results.txt`, `robust.txt`)
- Checks: 558 of 558 original trades as in round 120; 2,131 random trades fast vs plain engine, 0 different.
- All three together, $ a month at $33 a trade: 3 ATR original $+101 / +93 / +60 (46% wins, worst drop $565); **2 ATR + original exits $+149 / +124 / +100 (41%, $670, 12 losses in a row)**; lowest wick of 3 / 10 / 20 candles
  $+119 / +76 / +77, +84 / +73 / +37, +53 / +65 / +38; lowest body $+124 / +80 / +84, +95 / +72 / +40, +61 / +65 / +42.
- 2 ATR with fixed targets: 1:1 $+28 / -2 / +7, 1:2 $+57 / +29 / +19, 1:3 $+89 / +43 / +40, 1:5 $+87 / +55 / +41. Every fixed target earns less than the original exits with every stop but one or two period cells.
- Grid: gold gate 18, 5 beat random and have good neighbours, 3 by hand (two are the original); crypto gate 184, 26, 2 by hand (both earn less than the original).
- Tougher checks, crypto 2 ATR: A 1.75-2.5 ATR all positive and all above 3 ATR pass; B both coins pass; C 2x spread and one candle late pass; D without the best two trades 2025-26 is -$6 a month: FAIL (3 ATR: -$7, the same);
  E random 99.6 / 87.7 / 88.5%: FAIL by a little; F per $100 of worst drop $14.8 a month vs $16.5 for 3 ATR overall (better in each period on its own): FAIL. Reading: at the same $33 a tighter stop is a bigger position, so more
  money and more drop, not a new edge. All three setups together 2 ATR is a bit better per drop too ($20.1 vs $16.2).
- Second candidate, 4h crypto level with a 5m / 15m / 1h trigger and a 3 ATR stop of the small chart: $+400 / +333 / +109 (drop $3,046), $+298 / +285 / +119 ($1,597), $+181 / +130 / +66 ($993); per $100 of drop $10.8 / 16.3 / 14.9,
  no better than the original. Not for a $1,650 account.

## Part 2 (written 2026-12-24, before its results): the stop under the entry candle itself
User: "lowest wick/lowest body of the entry candle". Same setups, charts, exits, filter, pass rules and random test. Stops: WICK1 = the entry candle's low, BODY1 = its lowest body price (the open of a green candle), both exact
(at least 0.1 ATR away), the same with 0.5 and 1 ATR of room under them (the user's earlier rule: low - 1 ATR), next to ATR3 and ATR2. 2,496 tries, 624 of them ATR3 / ATR2 again. `python tools/round124.py entry` -> `results/round124/results_entry.txt`.
Question: does any of them earn more than 2 ATR + original exits ($+149 / +124 / +100, $20.1 a month per $100 of worst drop) in all three periods, or more per $100 of drop?

## Part 2 result (2026-12-24): the entry candle's wick earns a bit more on average but is bumpier; its body is too tight; 2 ATR stays the steady choice
(`results/round124/results_entry.txt`, `entry_extra.txt`; checks again 558 of 558 originals and 2,131 trades, 0 different)
- All three setups together, original exits, $ a month at $33 a trade: 2 ATR $+149 / +124 / +100 (41% wins, 12 losses in a row, drop $670, $20.1 per $100 of drop); **WICK1 $+226 / +83 / +110 (32%, 16, $743, $23.5)**;
  WICK1 - 0.5 ATR $+174 / +104 / +76 (38%, 13, $626, $22.5); WICK1 - 1 ATR $+130 / +83 / +87 (42%, 12, $617, $18.2); BODY1 $+276 / +76 / +128 (27%, 17, **$1,896**, $10.9); BODY1 - 0.5 $+186 / +98 / +82 (36%, 14, $633, $23.4);
  BODY1 - 1 $+141 / +76 / +95 (40%, 12, $683, $17.4).
- No entry-candle stop beats 2 ATR in all three periods. All win in 2017-22 and lose to it in 2023-24. Per $100 of each period's own drop WICK1 is 37 / 16 / 15 against 27 / 32 / 16. Without the best five trades of each period 2025-26 is about zero.
- Fixed targets with them: 1:1 to 1:3 $-37 to $+67 a month, far below the original exits again. Passes on 5m-trigger gold (1:1.5, 1:2) earn $11-38 a month: small.
- Per market (`results/round124/per_market.txt`, original exits, average $ a month / worst drop): gold 2 ATR $24 / $385, WICK1 $40 / $518, BODY1 $39 / $834; BTC $51 / $286, $45 / $992, $60 / $968; ETH $60 / $508, $89 / $432, $108 / $839.
  The wick stop helps ETH (all of its gain before 2023) and gold, and hurts BTC. Picking the best stop per market is seen after, not proven.
- Month by month for every year, per market and stop: `results/round124/months.txt` / `months.csv`; best months `best_month.txt`; every mix of stops `best_mix.txt` (rebuild trades.pkl first: `python tools/round124.py entry`).
  2 ATR, all three: best months 2017-05 $+1,871, 2020-08 $+1,455, 2026-08 $+1,275; worst $-184; middle month $+18; 59% of months up; best 3 months are 29% of all profit; only losing year 2022 ($-354).
- Best mix for the money per drop (seen after, 512 mixes): gold wick, BTC wick - 0.5 ATR, ETH wick $+232 / +110 / +120, drop $534. The simpler gold wick, BTC 2 ATR, ETH wick: $+215 / +132 / +123 (average $181), drop $584. The mix chosen on
  2017-22 alone (gold wick, BTC 3 ATR, ETH wick) made $+105 / +117 after, rank 56 of 512 after 2022; 2 ATR on all ranked 51.
- For trading it by hand (`results/round129/byhand.py`, 2026-12-24): MT5's own ATR is a simple average, the tests use Wilder's. With MT5's ATR: 642 trades, $16,178 at $33 a trade, $147 / $128 / $109 a month, 37% wins (test: 588, $15,993, $149 / $124 / $100, 41%). Same result, so the standard MT5 indicator is fine.
  Check times in Manila: gold every hour 3pm-11pm (2pm-11pm in US summer time); crypto 4h closes 6am, 10am, 2pm, 6pm, 10pm (US summer time 9am, 1pm, 5pm, 9pm; the 5am close is handled at 9am).
