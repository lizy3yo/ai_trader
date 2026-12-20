# Round 99 plan (written 2026-12-08, before any result of this round): EMA crossover strategies

The user: "can you test a strategy of different ema crossover strat". Earlier rounds only touched EMA crosses inside
bigger mixes (adaptive library F2: 10/40, 20/100, 50/200 with a 3-ATR stop; the session 9/21 + 20/50 system with many
extra filters; the EMA 8/13/21 fan). This round is a dedicated, plain sweep of the common EMA-crossover styles.

## Markets, data, costs
GOLD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, BTCUSD, ETHUSD (standard universe). XM minute data, New
York clock; bars built from minutes: 1-hour, 4-hour (blocks from 17:00 NY), daily (17:00 NY). Judged in 3 groups:
FX (7 majors pooled), GOLD, CRYPTO (BTC + ETH pooled). BUILD 2017-22, CHECK 2023-24, EXAM 2025-26 (data to 2026-11-27).
Today's XM spread (round 27 "today"), also 1.5 x spread. Swaps on rollovers. Every stop / target is checked on the
minute path (stop wins a tie). $ = R x $33 (the income-system trade size); $10 at the $500 x 2% account also shown.

## Rules (signal at a bar's close, filled at the next bar's open; longs fill at the ask, shorts exit at the ask)
EMA pairs: 9/21, 12/26, 20/50, 50/200. ATR(14) and ADX(14) on the same bars.
- P plain: fast EMA crosses above slow -> buy; crosses below -> sell. Exit at the next open after the cross back.
  Disaster stop 3 ATR.
- T trend: as P, but longs only while close > EMA200, shorts only while close < EMA200.
- A ADX: as P, but only when ADX(14) >= 25 at the cross.
- R 2R: the cross entry, stop 1.5 ATR, target 3 ATR (2R), no signal exit, out after 100 bars.
Sides: both, or long only. Tries: 4 pairs x 3 bar sizes x 4 styles x 2 sides = 96 per group, 288 in all.

## Works if (per group, each try on its own)
BUILD: n >= 100 trades, average R > 0 with t >= 2; CHECK > 0; EXAM > 0; > 0 at 1.5 x spread in all three periods;
then beats random entries (same market, bar size, side, stop / exit rule and hold in bars, random bar within +-60 days,
200 draws) in >= 90% of draws in BUILD and in CHECK + EXAM. Verdict "works (backtest)" only if all hold.
Family view also reported: how many of the 96 tries are positive in each period.

## Reported
Per try: trades a year, win %, average R, $ a trade, $ a week, BUILD / CHECK / EXAM, 1.5 x spread; best tries by
market. Tool: `tools/round99.py` -> `results/round99/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-08, `results/round99/results.txt`): FX and gold FAILED; crypto = candidate
- **FX: 0 of 96 pass; 0 of 96 positive in all three periods.** Every pair loses on its own (all tries pooled -$1.50 to
  -$7.50 a trade). 1h 9/21 plain on the 7 pairs: -$2.13 a trade, about -$77 a week.
- **GOLD: 0 of 96 pass.** 2017-22 is about $0 (BUILD t <= 1.3 everywhere). 31 of 96 are positive in all three periods,
  but only from the 2023-26 rally (long side). Example: 1h 12/26 + EMA200 long, $2 / $14 / $16 a trade.
- **CRYPTO: 15 of 96 pass the gate, 7 also beat random entries.** Those 7 are 1h 9/21 T long; 1h 50/200 P / T / A both;
  1h 50/200 A long; 4h 9/21 P long; 4h 12/26 T long; 4h 20/50 A both. The family is broad: 77 / 66 / 49 of 96 are
  positive. But CHECK / EXAM t is only 0.2-1.4, and the edge shrinks each period. Examples ($ a trade B / C / E, BTC + ETH):
  4h 12/26 T long $28 / $10 / $12 ($13 / $9 / $10 a week); 1h 50/200 A both $37 / $10 / $14 ($35 / $14 / $19 a week).
- These are the same long-trend family as the crypto Keltner bots. Whether they add dollars on top of those bots is
  not checked yet (next step). No bot built; live bots untouched. `results/round99/trades.pkl` must not be committed.

## Follow-up plan (written 2026-12-08, before its result): do the crypto finalists add money to the Keltner bots?
Baseline = the live crypto Keltner rule (BTC + ETH, 4-hour bars from 17:00 NY, close crosses above EMA24 + 2 x ATR24
(Wilder), buy next open, out at the next open after a close below EMA24, 3-ATR stop), rebuilt in the round 99 engine
(same costs, minute-path stops, $33 at the stop). For each of the 7 finalists: monthly correlation with Keltner;
share of finalist trades open at the same time as a Keltner trade on the same coin; average R of the finalist trades
that do NOT overlap; Keltner + finalist together vs Keltner alone: $ a week, worst drop, and $ a week at Keltner's
worst drop (scaled). **Adds money if** the combined $ a week at equal drop beats Keltner alone in BUILD, CHECK and EXAM.
Tool: `tools/round99b.py` -> `results/round99/overlap.txt`.

## Follow-up result (2026-12-08, `results/round99/overlap.txt`): NONE adds money -> round 99 FAILED on all markets
- Rebuilt Keltner baseline: $14.0 / $17.8 / $4.4 a week (B / C / E) at $33 per 3-ATR stop, worst drop -$208 / -$335 / -$487.
  (Older logs quote ~$94 a month for 2017-22 because they sized per 2 ATR; same trades.)
- **0 of 7 beat Keltner alone at equal drop in all three periods.** Several win in 2025-26 only, because Keltner itself
  was weak then.
- The key number: the finalists' trades that are NOT open alongside a Keltner trade lose in every period, for every
  finalist: -0.36 to -1.03R, i.e. -$12 to -$34 a trade. Their profit comes from the same crypto up-moves Keltner already
  catches (42-84% of their long trades overlap; monthly correlation up to +0.97 in 2025-26).
- Verdict: EMA crossovers add nothing to the current bots. Bots unchanged.
