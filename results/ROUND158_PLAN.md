# Round 158 plan (written 2026-12-26, before any result): First push + 20/50 + Breakout team on a $100K prop account, passed in 2 to 3 months?

User: "is this with the 20/50 good to have in the prop firm strat also, because as much as possible I want to pass it in 3 months at least or 2".
Streams (hour by hour, open profit and open loss): Breakout team (round 138: gold, crypto, US100 / US500 / dip bots), 20/50 gold 15m and First push (the bots' own backtests, paths from 1-minute prices).
Sets: team; First push; 20/50; First push + 20/50; team + 20/50; team + First push; team + both; team without its US100 bot + both. A trade against an open one on the same market is skipped (hedging is banned).
Risk at 1x on $100K: gold breakout $600, crypto $200, index bots $400, 20/50 $750, First push $500; multiplied by .5 / .75 / 1 / 1.25 / 1.5 / 2 / 2.5 / 3.
Accounts: GFT 2 Step GOAT (8% then 6%, 4% a day, 10% total) and 1 Step (10%, 3%, 6%), rules as in rounds 126 / 138. Exam starts every week, 2017-22 and 2023 to August 2026.
Read: passed within 2, 3 and 6 months, failed within 3 / ever, middle months to pass, fee per pass at $261 / $287. Pick on 2017-22: most passes within 3 months among sets and risks with failed <= 25%; then read 2023-26. Usable if passed within 3 months >= 50% there and failed <= 25%.
Then the funded phase apart (slower risk), 12 months, account lost <= 5%. Stress: losers 0.05R and 0.15R worse. Check: a plain walk in separate code on random starts.

## Result (2026-12-26, `results/round158/results.txt`, `more.txt`, `check.txt`; 96 random exams against a plain walk: 0 different)
- **2 Step: FAILS the plan.** Pick team + First push at 1.5x: 43% passed within 3 months, 42% failed (2023-26).
- **1 Step: PASSES the plan.** Pick **team + First push at 1x** (gold breakout $600, crypto $200, index bots $400 each, First push $500): passed within 2 months 53 / 41%, within 3 months 75 / 57%, failed 14 / 23%, middle 1.7 / 1.9 months (2017-22 / 2023-26).
  Losers 0.05R worse: 3 months 66 / 45%, failed 20 / 30%. 0.15R worse: 51 / 27%, failed 32 / 52%. **Starts in 2026: 29% passed, 54% failed within 3 months.**
  Buying again after a fail (2023-26, $287 each): 67% passed within 3 months, 97% within 6, 1.23 accounts, $353 in fees; 0.15R worse 40 / 81%, $476.
- **20/50 in the exam adds nothing to the speed:** team + both at 0.75x 44% in 3 months, 19% failed, the same trade-off as team + push. Team + 20/50 at 1x 38%, 38% failed. 20/50 alone 0%.
- **After passing (1 Step, 12 months, seen after, not picked in advance): team + 20/50 at half size** (gold $300, crypto $100, index $200, 20/50 $375): $1,095 / $1,140 a month to the user, no account lost, 0.15R worse $711 / $720, 0 / 3% lost. With First push added at half size 13-15% are lost, 0.15R worse 52-63%. The exam size after passing closes the account every time (1% open loss rule).
- First push and the US100 bot are open the same way on 1,443 of 2,060 nights, the other way on 5 (hedging, skipped in the test). Most margin $72,783, under the 80% line.
- Not modelled: GFT's spreads, lot steps, news rules. Rules as read 2026-12-22 to 25, prices the December sale ($287 / list $573).
- Rerun 2026-12-26 after fixing the 20/50's open profit in closed hours (round 159): team + 20/50 at 1x 1 Step fails more than 25% of early starts, the other numbers move by at most a few points.
