# Round 166 plan (written 2027-01-01, before any test result): enter only on the crossover, hold 1 to 3 minutes (gold)

User: "we dont need to have more profit ... make it proper, wherein you will only enter crossover or under ... where you will only wait 1-3 minutes depending or more".
**Idea:** gold M5 with EMA 8 / 13 / 21, held about 1 minute, also on a dip back into the lines.
**Entries:** E1 the cross candle closed (8 x 13); E2 live, the moment the 8 crosses the 13 inside the candle; E3 dip: after the closed cross, price comes back to the 8 within 3 candles; E4 closed with 8, 13, 21 in order. 5m and 1m charts; with the 4h 200 trend or both ways.
**Out:** after 1, 2, 3, 5, 10 minutes; or +$1, +$1.50, +$2.50 if reached first, else after 3, 5, 10 minutes. No add-ons, 0.05 lot. 8 x 2 x 14 = 224 versions on ticks (29 Jun to 12 Nov 2026) at XM's spread, $0.20 and zero.
**Long history:** 1-minute prices since 2015, out after 1, 2, 3, 5, 10 minutes (live cross on 5m only, seen at minute closes): 70 versions.
**Pass:** money at XM's spread on ticks and in 2017-22, 2023-24, 2025-26, and t above luck for the whole search. $0.20 is shown for a cheap broker.

## Result (2027-01-01; `results/round166/ticks.csv`, `history.csv`)
**FAILED.** Ticks at XM's spread: **0 of 224** make money; at $0.20: 7 of 224, best t 0.9; at zero: 63, best t 2.5. Long history: **0 of 70**.
- 5m, both ways, out after 3 minutes, 0.05 lot, since 2017: E1 -$73,086, E2 -$102,947, E3 -$38,963. Per trade before costs -$0.03, -$0.11, +$0.16; costs about $1.60 (about $2.80 on the 2026 ticks).
- The dip back to the 8 (E3) is the only entry with a steady edge before costs (t 4.0), worth $0.16 a trade: about a tenth of the cost.

## Follow-up (written 2027-01-01, before its result): "have you tried it really ... 5 minutes gold, from 30 seconds to 1 minute, the crossover of the 3"
Gold 5m, 8 / 13 / 21: CLOSED = first closed candle with all three in order; LIVE = the first tick inside a candle at which all three are in order. Both ways and with the 4h trend. Out after 30, 45, 60 seconds. Real ticks 29 Jun to 12 Nov 2026, plus 30 and 31 Dec 2026. 0.05 lot; XM's spread, $0.20, zero. Script `results/round166/three.py`.
**Result: FAILED.** 29 Jun to 12 Nov, both ways, XM's spread: CLOSED 30 / 45 / 60 s -$4,324 / -$4,611 / -$4,743 (1,283 trades, 25 to 29% won); LIVE -$5,311 / -$5,180 / -$5,171 (2,075 trades, 26 to 30%). Also negative at a $0.20 spread; LIVE makes $0.23 to $0.29 a trade before costs (t 1.2 to 1.3). CLOSED held 1 minute since 2017: -$59,522, every month negative.
On 30 and 31 Dec 2026: CLOSED -$75 / -$63 / -$78 (23 trades); LIVE -$18 / -$2 / -$3 at XM's spread and +$32 / +$48 / +$48 at $0.20 (33 trades): those two days were unusually kind to the live cross.

## Follow-up 2 (written 2027-01-01, before its result): "or we can enter like after it close that candle?"
Gold 5m, 8 / 13 / 21 in order: X0 = enter when the crossing candle closes (as before); X0c = only if that candle is the trade's colour; X1 = wait one more candle, lines still in order; X1c = that next candle also closes in the trade's direction, beyond the crossing candle's close. Out after 30 s, 1, 3, 5 minutes. Both ways, 0.05 lot, same ticks and 30 and 31 Dec 2026; 1, 3 and 5 minutes also since 2017. Script `results/round166/after_close.py`.
**Result: FAILED.** Ticks 29 Jun to 12 Nov, XM's spread, out after 30 s / 1 / 3 / 5 min: X0 -$4,406 / -$4,807 / -$5,101 / -$4,991 (1,290 trades); X0c -$3,808 to -$4,376; X1 -$2,847 / -$2,752 / -$2,426 / -$1,675 (1,176); X1c -$1,317 / -$1,229 / -$1,145 / -$876 (597). At $0.20 only X1 and X1c after 5 minutes are up ($428, $178). Since 2017 (1 / 3 / 5 min): X0 about -$60,000, X1 about -$50,000, X1c -$25,885 / -$25,381 / -$24,393; no year up in any.
Waiting one more candle is better before costs ($0.13 a trade since 2017, $1.30 on the 2026 ticks at 5 minutes), still below the cost.

## Follow-up 3 (written 2027-01-01, before its result): "can you check the exness zero and raw spread account"
Exness's own site refuses automated reading, so its gold cost is a range from third-party pages, per 1 lot: RAW $3.50 a side + $0.09 to $0.14 spread = $16 to $21 a round trip; ZERO $5.50 to $8 a side + $0 spread = $11 to $16 (zero spread is not promised all day). At 0.05 lot: Zero $0.55 / $0.80, Raw $0.80 / $1.05; $0 also shown. Same entries as before (closed, live, one more candle, confirmed) and exits 30 s to 5 min, mid prices from XM ticks less that flat cost; 1, 3, 5 minutes since 2017 at the same flat cost. No slippage, so this is the kind case. Pass as before: ticks and all three history periods up, t above luck for the search. Script `results/round166/exness.py`.
**Result: NOT PASSED, one 2026-only lead.** Costs found (third-party pages, none measured on gold, two agree on $3.50 Raw and $5.50 Zero a side): about $0.55 a trade (Zero) to $1.05 (Raw) at 0.05 lot, against about $2.80 at XM on the same ticks. Zero and Raw need a $200 first deposit (seen by one reviewer).
- Ticks at $0.55: closed 30 / 60 s -$1,494 / -$1,898; live 30 / 60 s -$666 / -$534; confirmed candle 60 s +$92, 5 min +$447; **one more candle, lines still in order, 5 min +$957** (1,176 trades, t 1.7; +$832 entering 1 s late; +$369 at $1.05).
- That best version since 2017 at $0.55: **-$13,608**, every year 2017 to 2025 down, 2026 +$3,126 (10 of 11 months up, t 2.3; +$1,643 at $1.05). Picked afterwards from many versions, so a demo watch at most.
- Philippine SEC: public warning on Exness, 8 Jan 2026 (not authorised to solicit); no block reported. XM: warning in March 2024 and a later order.
