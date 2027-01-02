# Round 168 plan (written 2027-01-02, before any result): the HowToTrade 8/13/21 video, exact rules
User: https://www.youtube.com/watch?v=es89zSNgKQ4 "can you check on this". HowToTrade, "Learn How To Trade The 8, 13, 21 EMA Trading Strategy", August 2024, 6 minutes.
**What the video says:** any market, any chart; example EURUSD 5m. Buy when the 8 EMA crosses above both the 13 and the 21, sell when it crosses below both. Get in at once (a good candle or a pullback is also allowed). Stop just past the last swing low / high. Target 1:1, 1:1.5, 1:2, 1:3 (up to 1:5) or the next top / bottom; or stay in until the 8 crosses back over both. No trend filter, no hours. It shows one winning buy and one winning sell; no win rate, no test.
**New against rounds 69, 95, 119, 121, 134, 135, 146, 164-166:** the stop past the last swing, no trend filter, and the forex pairs on 5m with this exact cross.
**Rules tested:** entry = first closed candle with the 8 beyond BOTH lines after it was not; next minute's open. Swing = last low (high) with 3 higher lows (lower highs) on each side, known 3 candles later, and beyond the entry price; stop = that swing minus (plus) 0.1 ATR(14), at least 0.5 ATR away. Exits: 1R, 1.5R, 2R, 3R, 5R, TOP (last swing high / low on the other side if at least 0.5R away, otherwise 2R), BACK (8 back beyond both lines; stop stays). Out after 30 days at most. One trade at a time.
**Markets:** gold, EURUSD, GBPUSD, AUDUSD, NZDUSD, USDCAD, USDCHF, USDJPY, BTC, ETH, US100, US500. **Charts:** 5m (main), 15m, 1h, 4h. 12 x 4 x 7 = 336 versions, plus the same with the 4h 200 EMA trend = 672. XM's spread at today's level + swaps + $0.07 on gold.
**Pass:** 100+ trades; money in 2017-22, 2023-24 and 2025-26 and at 1.5x spread; t above the best of 672 tries with luck only (about 3.2). Also shown without costs, to see if there is an edge at all. A passer then needs: second code, 1 minute late, random entries.
Tool `tools/round168.py`.

## Result (2027-01-02; `results/round168/scores.csv`, `tables.json`, `check.py`; prices 2017-01 to 2026-11-27)
**0 of 672 pass. FAILED.** 125 make money, 375 without costs; 29 are up in all three periods with 100+ trades, but the best t is 3.04, under the 3.2 that 672 tries give by luck.
- **The video's own example, EURUSD 5m, both ways:** loses at every exit. 1:1 -2,840R (39% wins), 1:2 -1,863R = **-$61,488 at $33 a trade** (7,048 trades, 25% wins), 1:3 -1,265R, 8 crossing back -6,709R. Without costs it still loses (-0.01 to -0.07R a trade): no edge there at all.
- **Gold 5m:** 1:2 -$22,587 (6,740 trades, 31% wins); with the 4h 200 trend -608R. Without costs about zero.
- By chart, versions that make money: 5m 2 of 168, 15m 12, 1h 43, 4h 68.
- **Best, WATCH only (not the video's rule: 1h chart AND the 4h 200 trend added):** US100 1h 3R +119R, 569 trades, 32% wins, t 2.7, $3,927 in ten years ($33 a month), drop $658, t 2.6 at 1.5x cost; gold 1h until the 8 crosses back +176R, 1,254 trades, 29% wins, t 2.7, $5,805 ($49 a month), drop $858, nearly nothing in 2023-24; Bitcoin 1h the same way t 3.0 but zero in 2025-26. Same family as round 121's gold 1h 8/13/21.
- Second, plain candle-by-candle code: every signal found again on EURUSD 5m (1,703), gold 5m (939) and US100 1h (1,483); all results identical once swap is added.
The swing stop did not rescue the cross. Next round is 169.

## Follow-up (written 2027-01-02, before its result): "who said a 1:2 tho, we only need a small profit each time, like hold it for 30 seconds or more"
The video's exact cross (8 beyond both the 13 and the 21, their order does not matter), closed candle, gold, 5m and 1m, both ways and with the 4h 200. One trade at a time, 0.05 lot.
- **Real ticks (29 Jun to 12 Nov 2026):** out after 30 s, 1, 2, 3, 5 minutes; or a small profit of $0.50, $1, $1.50, $2.50 in gold's price with a stop as big, 3 times as big, or the video's stop (past the last swing). 4 x 17 = 68 versions at XM's spread, $0.11 (best Exness case) and zero.
- **Minutes since 2017:** out after 1, 2, 3, 5 minutes, XM and $0.11.
**Pass:** money at XM on ticks and in 2017-22, 2023-24, 2025-26, t above 2.5 (best of 68 by luck). $0.11 is shown for a cheap broker. Rounds 165 and 166 failed with nearly the same cross; the swing stop is new. Script `results/round168/quick.py`.
**Result: FAILED.** Ticks at XM's spread ($0.55 middle): **0 of 68 make money**; $0.11: 3 of 68, best t 0.6; zero: 17, best t 1.1.
- Gold 5m, both ways, 0.05 lot, XM: out after 30 s / 1 / 2 / 3 / 5 min -$4,519 / -$4,549 / -$4,760 / -$4,596 / -$3,959 (1,435 trades, 23 to 42% won). Without costs 48 to 51% won and about -$0.05 to -$0.52 a trade: a coin flip. The spread takes about $2.80.
- Small profit +$1 with the video's swing stop: **86% won, -$3,184**, worst single loss -$196 against $5 wins. +$2.50, swing stop: 77% won, -$2,606.
- Since 2017, out after 1 minute, 5m: -$50,056 at XM (39,675 trades, no month up), -$22,532 at $0.11 (2 of 119 months up), -$710 without costs. All 32 long-history versions lose, at both costs.

## Follow-up 2 (written 2027-01-02, before its result): "7 should be above 13 and 13 should be above 21"
Same test as the quick exits above, but the signal is the first closed candle with all three lines in order (8 > 13 > 21 for buys, 8 < 13 < 21 for sells). Also with a 7 in place of the 8, as typed. Rounds 164 to 166 tested this order already, without the swing stop. Same pass bar. Script `results/round168/order.py`.
**Result: FAILED.** All three in order, ticks at XM's spread: **0 of 68 up with the 8, 0 of 68 with the 7**; at $0.11 6 of 68 each, best t 0.9 ($616 in 4.5 months); without costs 15 and 16.
- Gold 5m, both ways, 0.05 lot, XM: 30 s / 1 / 3 / 5 min -$4,416 / -$4,833 / -$5,163 / -$4,723 (1,296 trades, 25 to 39% won); +$1 with the swing stop 88% won, -$1,515, worst loss -$202.
- Since 2017, out after 1 minute: -$46,659 at XM, -$21,644 at $0.11, -$1,853 without costs (35,983 trades).
In about half the cases the two signals come on the same candle (Aug to Nov 2026).
**Held as long as the chart example (35 minutes), asked by the user (`hold.py`, overlapping trades allowed):** ticks, 1,296 trades, 45% won, average win $32.68, average loss $33.39, -$4,954 at XM; since 2017 -$44,060 at XM, -$19,914 at $0.11, -$566 without costs, every year down at XM. 15 and 60 minutes also lose every year. The chart's own trade (15 Oct 2026, 3:30 PM Manila): -$6.80 after 30 s, -$8.10 after 5 min, +$24.50 after 35 min; the next five signals that day all lost at 35 min (-$133.85). The example had been picked because the lines stayed in order afterwards, so it was a kind one.

## Follow-up 3 (written 2027-01-02, before its result): "most of that won tho, as you can see in here we can get out soon"
Same signals (8, 13, 21 in order on a closed gold 5m candle), ticks 29 Jun to 12 Nov 2026, 0.05 lot, one trade at a time, both ways and with the 4h 200. Ways to get out while it is up, each with the stop past the last swing, or a stop of 1 ATR(14), and out after 35 minutes, or after 5 days at most:
- take profit at +$5, $10, $15, $20, $30, $40 (gold +$1, 2, 3, 4, 6, 8);
- following stop: gives back $5, $10, $15 or $25 from the best price, working once the trade has been up that much;
- out when the first 5m candle closes against the trade.
11 exits x 2 stops x 2 time limits x 2 trends = 88 versions, at XM, $0.11 and zero. Since 2017 on minutes: the candle exit, and the best of the others. Also counted: how many signals were ever up $5 to $30 within 35 minutes.
**Pass:** money at XM on ticks and in 2017-22, 2023-24, 2025-26, t above 2.6. Script `results/round168/soon.py`.
**Ticks: 0 of 88 at XM; 23 of 88 at $0.11, best = follow, give back $5, swing stop, 5 days: +$1,138, t 1.9.** Check since 2017 (written before its result): that exit and take $10, minutes, all distances and costs as today's share of gold's price, results in today's dollars. Inside a minute the order of high and low is unknown, so two runs: low first (hard) and high first (kind); the truth is between, compared with the ticks for 29 Jun to 12 Nov.
**Result since 2017: FAILED, 2026 only.** Follow / give back $5 at $0.11: -$6,834 (hard run) and -$33,542 (high-first run) in today's dollars, 2026 +$2,658 / +$3,884; in the tick period the two runs make $771 and $713 against $1,138 on real ticks. Take $10: -$21,559 / -$20,637, 2026 +$609 / +$893. First candle against: -$44,980 at XM, every year down. 69% of signals were up $10 at some moment within 35 minutes, 34% up $30, but the losers average $31 to $62.

## Follow-up 4 (written 2027-01-02, before its result): "how about we have a stop loss on that one candle of the entry?"
Same signals (8, 13, 21 in order, closed gold 5m candle), 0.05 lot, one at a time. Stop = the low (buy) / high (sell) of the candle that gave the signal: WICK, or its body's far end: BODY; no extra room, at least $0.30 in gold's price away. Out: take $5, 10, 15, 20, 30, 40; follow / give back $5, 10, 15, 25; first candle against; 1, 2, 3, 5 times the risk; only the stop or 35 minutes. 16 exits x 2 stops x 2 time limits (35 min, 5 days) x 2 trends = 128 versions, ticks 29 Jun to 12 Nov 2026 at XM, $0.11, zero. Then since 2017 on minutes: 1, 2, 3, 5 times the risk and the candle exit, WICK, both costs.
**Pass:** as before, t above 2.7. Script `results/round168/candle_stop.py`.
**Result: FAILED.** Ticks, XM: **0 of 128**; $0.11: 6 of 128, best +$88, t 0.3; no cost: 45, best t 2.0. The stop does its job (average loss with take $5: $15 instead of $48) but it is hit far more often: wins fall from 88% to 61%, total -$3,810 instead of -$1,515. Middle stop $17 at 0.05 lot, of which the XM spread is $2.75.
Since 2017, WICK, today's dollars: XM -$42,415 (5 times the risk) to -$90,793 (first candle against), every year down; $0.11 -$2,972 to -$23,282, 5 times the risk up $5,177 in 2026 and about flat or down before.

## Follow-up 5 (written 2027-01-02, before its result): "why not enter the first green? ... the next candle has a long wick, we can only get that"
Gold 5m, 0.05 lot, one at a time, ticks 29 Jun to 12 Nov 2026 at XM, $0.11, zero. Only the NEXT 5-minute candle is used: take $2.50, 5, 7.50, 10, 15 or 20 if its wick reaches it, otherwise out when that candle closes.
- **Entry ORDER:** 8, 13, 21 in order on a closed candle (as before). **Entry GREEN (earlier):** the first green candle (red for sells) that closes beyond all three lines with the 8 already beyond both the 13 and the 21; the 13 and 21 need not be in order yet.
- **Stop:** the entry candle's low / high, the last swing, or none (out at the candle's close anyway).
- With and without the 4h 200. 2 x 6 x 3 x 2 = 72 versions. Also counted: how often the next candle's wick gets that far at all.
**Pass:** money at XM with t above 2.6; only then the check since 2017. Script `results/round168/wick.py`.
**Result: FAILED.** 0 of 72 at XM, 0 of 72 at $0.11. The next candle's wick is up $5 in 51% of cases and $10 in 31%, but XM's spread is $2.75 and the rest lose $11 to $14 on average. Take $5: ORDER 50% won, -$4,348; GREEN 53% won, -$4,133 (edge stop). Without costs about zero.

## Follow-up 6 (written 2027-01-02, before its result): "not the next candle wick only, we can still have profit into it"
Entry GREEN from follow-up 5, but staying in until the profit is there: the 11 get-out-while-up exits of follow-up 3 (take $5 to $40, follow / give back $5 to $25, first candle against), stop at the entry candle's edge or past the last swing, 35 minutes or 5 days at most, with and without the 4h 200: 88 versions, XM, $0.11, zero. Entry ORDER was done in follow-ups 3 and 4. Also counted: signals ever up $5 / $10 / $20 within 35 minutes, and before the edge stop.
**Pass:** money at XM, t above 2.6; only then the check since 2017. Script `results/round168/green_hold.py`.
**Result: FAILED.** XM: 0 of 88, best -$416. $0.11: 30 of 88, best +$660, t 0.9; no cost: 58, best t 2.9 (follow, give back $5, edge stop, 35 min, +$1,206). 70% of first-green signals are up $10 within 35 minutes, 53% before the edge stop. Take $10: edge stop 54% won, average loss $17.80, -$3,674; swing stop 79% won, average loss $53.50, -$3,122. First green is a little better than waiting for the order, not enough to pay XM's spread.

## Follow-up 7 (written 2027-01-02, before its result): "i think we can minimal the loss tho"
Gold 5m, 0.05 lot, one at a time, out after 35 minutes at most, ticks 29 Jun to 12 Nov 2026 at XM, $0.11, zero. Entries GREEN and ORDER, with and without the 4h 200. The loss includes the spread.
- **Ways to keep the loss small (10):** fixed stop of $4, $6, $8, $10, $15; edge stop plus out if not in profit after 30 s, 1 min, 2 min; edge stop moved to break-even once up $5; fixed $10 stop moved to break-even once up $5.
- **Take profit (6):** $5, 10, 15, 20, 30, or follow and give back $5.
10 x 6 x 2 x 2 = 240 versions.
**Pass:** money at XM, t above 2.9; only then the check since 2017. Script `results/round168/small_loss.py`.
**Result: FAILED.** XM: 0 of 240, best -$1,397; $0.11: 8 of 240, best +$494, t 0.9; no cost: 80 of 240, best t 2.9. The loss does get smaller (average $4.50 with a $4 stop against $17) but wins fall with it (take $10: 54% at the edge stop, 37% at $10, 21% at $6, 11% at $4), and the result stays about -$2.90 a trade whatever the stop, which is XM's spread of $2.75. Break-even at +$5: average loss $9.20, 34% won, -$3,567.
