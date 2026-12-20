# Round 26 plan (written 2026-11-30): the crypto "second leg" as its own bot (follow-up, not a fresh pre-registration)

Rounds 22-25 (18 new ideas) failed. The one rule of my own that held up is the round 20 add-on: once a BTC / ETH Keltner
breakout is already +2 ATR in profit, buy one unit; it leaves with the breakout (close below EMA 24, or the breakout's
3-ATR stop) or at its own 3-ATR stop. Rounds 20-21 judged it only as an add-on to the live bots (pyramiding).
Here it runs ALONE as a separate bot ("Crypto Second Leg"): it tracks the breakout signal virtually (no first unit held),
so the live Keltner bots stay untouched and the user can run either, both, or neither.
Rule fixed in round 20 before any result (`tools/round20.py` variant P1, add-on units only); 2025-26 was first seen in round 21.
Status if it passes: FOLLOW-UP PASS (the 2017-22 / 2023-24 add-on results were already known when this standalone gate was
written; 2025-26 is the honest out-of-sample period).

Standalone gate (same as rounds 22-25): BUILD 2017-22 >= 40 trades, average >= +0.20R, monthly t >= 2.0, both coins > 0,
beats random timing (round 21 control: add-ons at random bars, 0% of 200 draws matched); CHECK 2023-24 average > 0;
EXAM 2025-26 average > 0 and $/month > 0. Also reported: $/month, worst drop, Sharpe, years up, monthly correlation with the
Keltner bots, lot size at $1,650. Tool: `tools/round26.py` -> `results/round26/results.txt`.

## Result (2026-11-30, `results/round26/results.txt`): FOLLOW-UP PASS (standalone gate)
| Period | Trades | Avg per trade | $/month | Worst drop | Sharpe | Keltner bots: $/month, worst drop |
|---|---|---|---|---|---|---|
| 2017-22 | 111 | +1.10R (+$36) | $56.0 (t 2.81) | -$192 (12%) | 1.15 | $82.9, -$278 |
| 2023-24 | 44 | +0.89R (+$29) | $53.9 (t 1.94) | -$148 (9%) | 1.37 | $75.1, -$338 |
| 2025-26 | 30 | +0.50R (+$17) | $21.5 (t 1.00) | -$268 (16%) | 0.72 | $17.2, -$542 |
- Both coins positive in every period; add-ons at random bars lose (round 21 control, 0 of 200 draws match).
- Per dollar of worst drop it earned about the same as the Keltner bots in 2017-22 ($56.0 x 278/192 = $81 vs $83) and more
  in 2023-24 ($123 vs $75) and 2025-26 ($43 vs $17).
- Weak spots: monthly results correlate +0.92 to +0.96 with the Keltner bots (same trends, later entry) -> an ALTERNATIVE
  to the Keltner bots, not a new source of money; running both = pyramiding (round 21: worst drop -$810 at $33 a unit).
  Win rate 37-50%; 2017 is 61% of the 2017-22 profit; in 2025-26 the best 5 trades are more than all the profit.
- Lot size at $1,650: same stop as the Keltner bots (3 x ATR(24) on 4-hour bars) -> BTC smallest position ~$25 risk, ETH
  ~$2 (`results/LOT_CHECK.md`), both fit $33.
- Live bots NOT changed; no bot file written.
