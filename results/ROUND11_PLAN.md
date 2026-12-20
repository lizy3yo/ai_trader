# Round 11 plan (written 2026-11-30, before any result) - entries and exits for the crypto Keltner bots

Scope gold / majors / BTC / ETH. The crypto Keltner rule (BTC / ETH 4h: buy at the next open after a close above EMA(24) +
2 x ATR(24); exit at the next open after a close below EMA(24); stop 3 x ATR) passed, but only its length, multiplier,
spread, bar size and a late fill were ever checked - never its entry or exit style. (The Larry Williams daily breakout on
gold / FX was considered and dropped: already tested, loses - batch 10, round 2.)
Simulation: XM 1-minute data -> 4-hour bars, XM spread floor + swaps (round 7 rules); R = profit / 3 ATR; 1R = $33.
- BASE: the rule above.
- E1 pullback entry: a buy limit at the band (EMA + 2 ATR of the signal bar) for 3 bars (one-point trade-through), else no trade.
- E2 spread timing: if the entry bar's opening spread is > 2 x its median over the previous 180 bars, wait up to 2 bars.
- X1 chandelier exit: close < highest high since entry - 3 ATR.   X2 faster exit: close < EMA(12).   X3 slower: close < EMA(48).
Pass: on BOTH BTC and ETH, in 2017-22 and 2023-24, dollars a month above BASE AND Sharpe (monthly) at least BASE's;
then 2025-26 is shown and must agree.
Tool: `tools/round11.py` -> `results/round11/results.txt`.

## Result (2026-11-30, `results/round11/results.txt`): FAILED, 0 of 5 - the original rule stays
BASE (research re-run, $33 a trade): BTC $38 a month 2017-22 / $56 2023-24, ETH $49 / $22. Pullback limit entry misses the
best runs (BTC $23 / $41); waiting out wide spreads changes nothing (the 4-hour opens are rarely wide); chandelier, EMA(12)
and EMA(48) exits each lose on at least one coin and period. Same lesson as the breakout exits: the plain rule is the best
version of this edge.
