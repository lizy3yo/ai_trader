# Crypto breakout combo plan (2026-11-26), written before running

User asked to check the two crypto passes together.
- A = Bollinger(40, 2.5) breakout above EMA200 + Force Index exit, 2 ATR backup stop (batch 4, `yt_batch4_test.bb_force`)
- B = Keltner EMA24 +- 2 ATR breakout, exit on a close below the EMA (batch 11, `yt_batch11_test.keltner_mid`; risk unit 2 ATR)
Markets: BTCUSD + ETHUSD, 4h bars, XM costs + swaps, 2013+ (whatever each coin's history allows).

Portfolio: each rule trades each coin on its own (up to 4 open trades). Every trade risks a fixed % of current equity
(1% base; 0.5% also shown). Equity is marked to market at every 4h close (open trades valued at the close), so drawdowns
include losses inside open trades.
Variants: (1) A alone, (2) B alone, (3) A + B both, (4) A + B but max one position per coin (first signal wins).
Benchmark: 50/50 buy-and-hold BTC + ETH (rebalanced yearly) over the same period.
Report: CAGR, worst drop, monthly Sharpe, months positive, worst year, correlation of A and B monthly results, by year.
Judgement: the combo is worth it if (3) or (4) has a better Sharpe than A alone AND a worst drop no deeper than A alone
at the same risk per trade. Otherwise A (or B) alone is enough.

## Result (2026-11-26)
Monthly results of A and B correlate +0.74 (mostly the same edge). At the same risk per trade, A+B (both) doubles the risk and the drop (-32% vs -18% at 1%); one-position-per-coin gives Sharpe 1.29 vs 1.25 but a slightly deeper drop (-20% vs -18%). By the rule written above: not worth combining; running both is about the same as running one at double risk. B alone has the mildest worst year (-2%) and Sharpe 1.29-1.31. 2017 dominates every curve; 2025-26 are much weaker (+2..21%).
