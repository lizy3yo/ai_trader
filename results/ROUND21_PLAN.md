# Round 21 plan (written 2026-11-30, before any 2025-26 result for these rules)

## A. Exam-only follow-up of round 20 pyramiding on the crypto Keltner bots (like rounds 8 A / 13)
Round 20 (pre-registered gate: more $ at equal drawdown AND a higher monthly Sharpe) FAILED for P1 / P2 only on the
Sharpe part: at equal worst drawdown P1 made $101.9 vs $82.9 a month in BUILD and $92.0 vs $75.1 in CHECK, but its
Sharpe was 1.27 vs 1.35 in BUILD. The add-on units alone averaged +1.10R (BUILD) and +0.89R (CHECK).
The round 20 verdict stays FAIL. This follow-up asks one new question on data not yet seen for pyramiding (2025-26),
with rules fixed exactly as in round 20 (`tools/round20.py`, nothing re-tuned):
P1 (one add-on at +2 ATR) and P2 (add-ons at +2 and +4 ATR) pass the exam only if, in 2025-01 to 2026-11, ALL of:
(a) dollars a month at the base's worst drawdown > the base's dollars a month;
(b) the add-on units' average R > +0.20R;
(c) monthly Sharpe >= the base's Sharpe - 0.10.
A pass here is reported as "passed a follow-up exam", not as a full pre-registered pass.

## B. The same pyramiding on the gold trend bot (new market for the idea; full gates)
Gold bot re-simulation as round 18 B0 (H1, 360-bar high breakout above EMA 400, stop 3 x ATR(14), target 5 x ATR(14)).
- G1: one add-on unit when a close is >= entry + 2 x ATR(entry); the add-on enters at the next open with its own 3-ATR
  stop and the SAME target price as the base trade; it leaves with the base (target) or at its own stop.
Pass (round 20's original gate): more dollars a month at equal worst drawdown AND a higher monthly Sharpe than B0 in BUILD
2017-22 AND CHECK 2023-24; EXAM 2025-26 must agree on dollars a month.

Lot check at $1,650 for any pass (two units open at once).
Tool: `tools/round21.py` -> `results/round21/results.txt`.

## Result (2026-11-30, `results/round21/results.txt`): A passes the follow-up exam (both P1 and P2); B fails
- A crypto Keltner pyramiding, 2025-01 to 2026-11 (first look at this period for pyramiding):
  - base (current bots): $17.2 a month, Sharpe 0.32, worst drop -$542.
  - P1 one add-on at +2 ATR: $38.7 a month, Sharpe 0.47, drop -$810; at the base's drop $25.9 a month; add-ons +0.50R
    (30) -> (a) ok, (b) ok, (c) ok = PASS (follow-up exam).
  - P2 add-ons at +2 and +4 ATR: $55.6 a month, Sharpe 0.55, drop -$910; at the base's drop $33.2; add-ons +0.56R (48)
    -> PASS (follow-up exam).
  - Status: the round 20 pre-registered verdict is still FAIL (BUILD Sharpe 1.27 vs 1.35). Pyramiding has now earned
    more per unit of drawdown in all three periods and its add-ons were positive in all three; it is a follow-up pass,
    not a clean pass. Robustness checks: `results/round21/check.txt`.
- B gold pyramiding: fails (BUILD at equal drop $4.3 vs $5.1, add-ons +0.06R; CHECK Sharpe 1.25 vs 1.30).
- Lot size at $1,650: each unit is sized like today's trades (BTC smallest position about $25, ETH $2.06 against $33),
  so both units fit; with both coins pyramided the most at risk at once is 4 x $33 = $132, under the $165 daily limit.
