# Round 125 plan (written 2026-12-24, before any result): the by-hand set is too small in dollars - more risk on $1,650, or a prop account

User: "this is too low tbh" (about $134 a month for the three by-hand setups at $33 a trade on $1,650). Goal $20 a day, about $420 a month.
Sets (round 124, original exits): A = 2 ATR on gold, BTC and ETH; B = entry candle wick on gold and ETH, 2 ATR on BTC (picked after seeing round 124, so optimistic).
1. Own $1,650, fixed $ a trade ($33, 50, 75, 100, 150): from every month 2017-01 to 2025-11 as a start, 12 months: average $ a month, share of starts that lose half of the account, and that lose everything.
2. GFT 2 Step GOAT, December 2026 rules, engine of round 117 (`results/round117/size50.py`), real lot rounding, GFT commissions: $100K and $50K, exam 0.25 / 0.5%, funded 0.2 / 0.3% a trade; stress = every loser 0.15R worse.
3. What that engine leaves out and matters here: open profit given back. Hourly equity of the set in R: worst fall inside a trading day from the higher of balance and equity at 5 pm New York, days at or over the 4% limit
   at each risk; worst open loss against the 1% Goat Guard line.
Usable if: pass >= 80% and alive >= 90% in both eras (2017-22, 2023-26), no 4% day in the history at that risk, stress still pays more than $134 a month. Tool `tools/round125.py` -> `results/round125/results.txt`.

## Result (2026-12-24, `results/round125/results.txt`): more risk scales the danger just as fast; the by-hand set does not fit the prop rules as well as the ten bots
- Trades identical to round 124 (A 588 trades $15,993; B 624 trades $21,506).
- Own $1,650, set A, 12-month starts, average $ a month 2017-22 / 2023-26: $33 a trade 136 / 100; $50 206 / 151; $75 308 / 227 (account falls by half in 3 / 8% of starts); $100 411 / 302 (8 / 17%, gone 0 / 3%);
  $150 617 / 453 (13 / 28%, gone 3 / 14%). Worst drop of the whole history scales from $670 at $33 to about $1,520 at $75 and $2,030 at $100.
- GFT $100K: **FAIL by the plan.** A with 0.5% exam / 0.3% funded pays $583 / $382 but open profit given back breaks the 4% daily limit on 2 days at 0.3% and 8 days at 0.5% (one day fell 15.4R; set B 25.2R), which the replay does
  not count; at the safe 0.2% it pays $298 / $80 (B $340 / $304), and 2023-26 exams at 0.25% pass only 69 / 74% in up to two years.
- So for a bigger income the ten bots on a $100K 2 Step GOAT (round 117: $543 / $386 a month with real lots, about $200 under the stress, pass 100%) are still the best route found.
