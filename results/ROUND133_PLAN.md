# Round 133 plan (written 2026-12-24, before any result of this round): can a setup win 50% or more of its trades and still make money?

User, about the 20/50 with their rule on gold 1h (32% wins): "is it only 32% win rate i aim for the 50% or more, to make it profitable at least, can you look into it".
Entries and stops stay as they are; only the way out changes. Setups: **Y** = the user's rule of round 132 (at most one close past the 20 EMA), gold 1h (main), also gold 15m, 30m, BTC 1h, ETH 1h; **B** = the breakout setups with a 2 ATR stop (gold 1h, BTC 4h, ETH 4h).
Ways out (R = the risk): BASE; one target at 0.5, 0.75, 1, 1.5, 2, 3R; HALF at 0.5, 0.75, 1, 1.5, 2R (half closed there, stop of the rest moved to the entry, rest as BASE); BE1 (nothing closed, stop to the entry at 1R). A win = the whole trade ends above $0 after spread and swaps. One trade at a time.
$33 a trade, 2017-22 / 2023-24 / 2025-26.
**Passes**: 50% wins or more in total and at least 45% in each period, money made in every period, and better than 95% of random entries (same market, chart, side of the 4h trend, stop size and way out). Many tries (8 setups x 13 ways out), so a pass is still only a candidate. Must reproduce 71 trades / $1,972 and 588 trades / $15,993.
Also shown: win rates of the bots in the running team. Tool `tools/round133.py`.

## Result (2026-12-24, `results/round133/results.txt`, `smooth.txt`): 50% wins is possible, but it costs more than half of the money
- Both totals reproduced (71 trades $1,972; 588 trades $15,993).
- **The user's rule, gold 1h: fails.** 1R target: 50% wins, $3 in 10 years. Half at 0.5 / 0.75 / 1R: 62 / 53 / 50% wins, $0 / 1 / 2 a month, no better than random entries (34-56% as good). BASE: 32% wins, $17 a month; average win $154, average loss $33, so it breaks even at about 18% wins. 30m, 15m, BTC, ETH: no pass.
- **Breakout, 3 markets, half closed early, rest with the normal exit and stop at the entry:** half at 0.5R 66% wins (68 / 63 / 63), $64 / 29 / 40 a month, average $52; 0.75R 56% (59 / 54 / 54), $63 / 46 / 44, $56; 1R 51% (55 / 49 / 47), $76 / 56 / 45, $66. BASE 41% wins, $149 / 124 / 100, $134.
  Passing single setups: gold half at 1R (58%, random as good 0%) and 1.5R (51%, 0%), BTC half at 0.5R (67%, 2%) and 0.75R (53%, 3%). ETH: 7-11%, no.
- Not smoother: months up 55-57% against 59%, losing months in a row 6-7 against 6, worst drop $525-537 against $670. Raised to the same worst drop the early versions make $66-84 a month against $134. A full 1R target on the breakout: 51% wins, $20 a month.
- Half closing needs at least 0.02 lots, so it is mostly impossible on the $1,400 demo (gold trades 0.01). Kept: BASE everywhere. Bots untouched. Next is round 134.
- Running team: gold 39%, BTC 39%, ETH 42%, US100 47%, US500 46%, S&P dip-buyer 73% wins (average win 0.7 of a loss, only $1 a month).
