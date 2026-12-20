# Cross-market lead-lag on daily bars (written 2026-11-29, before any result)

User: "further more -- explore more -- strategize more". Almost every chart-rule family is already tested
(`results/yt_hunt/TESTED_FAMILIES.md`). One family that is NOT: **one market's move predicting ANOTHER market's next
days** (e.g. a big S&P drop -> the yen or gold the next day; a gold rally -> silver or AUDUSD; Asia indices -> Europe).
Pairs trading (a spread between two markets reverting) and cross-market ranking were tested; a directional lead from
market A to market B was not. Daily bars keep the spread small against the move, so costs matter less than in the
scalping searches.

## Markets (22; all XM CFDs, daily bars on the XM server day, which ends 17:00 New York)
EURUSD GBPUSD USDJPY USDCHF USDCAD AUDUSD NZDUSD, GOLD SILVER, BTCUSD ETHUSD, US500 US100 US30 US2000 GER40 UK100 FRA40
EU50 JP225 HK50 AUS200. (Oil / gas left out: XM's cash commodity prices jump at contract rolls.)

## Rule (every ordered pair A -> B, A != B)
- At the close of day d: z = (close_A[d] - close_A[d-L]) / (ATR20_A[d] x sqrt(L)), L = 1 or 5 days.
- If z > 1 (A rose a lot) or z < -1 (A fell a lot): trade B at B's next daily open.
  FOLLOW = trade B in A's direction; FADE = trade B against it.
- Exit at B's close after H = 1 or 5 of B's trading days (H = 1: in and out the same day, no swap).
- Disaster stop 2 x ATR20_B (of the day before entry); R = profit / stop distance. One trade at a time per rule.
- 22 x 21 pairs x 2 L x 2 H x 2 modes = 3,696 rules. A = B rules (a market's own momentum / reversal, already tested)
  are run only as a control.

## Costs
No recorded spreads exist before ~2016 for every market, so each market pays the median XM spread of 2023-2026 (from the
MT5 hourly files) x 1.1: at entry the median of the day's first hourly bar, at exit the median of the day's last hourly
bar (opens and closes are the dearest hours). FX in pips; gold, silver, crypto and indices as a share of price (so old
years are not charged today's point spread on a much lower price). Longs buy at the ask; shorts pay the spread on exit.
Today's XM swaps for each rollover held (FX / metals Wednesday x3, indices Friday x3, crypto every night; non-FX scaled
to the price of the time).

## Periods and pass (fixed now)
BUILD 2011-2018, CHECK 2019-2022, EXAM 2023-2026 (a market that starts later simply has fewer build trades).
- Per rule: BUILD >= 60 trades, per-day t >= 3, positive with double spread -> CHECK average R > 0 and t >= 1.5 ->
  EXAM average R > 0 = PASS. Expected passes by luck across 3,696 rules: well under 1.
- Family view: each (L, H, mode) pooled over all 462 pairs, and pooled by group (FX -> FX, indices -> FX, FX -> indices,
  metals, crypto, indices -> indices): BUILD t >= 3, CHECK t >= 2, EXAM > 0 = family PASS.
Passes are then shown with trades per month, $ per month at $10 risk, worst month / drop and R by year, plus the A = B
control for the same B (a lead from A must beat B's own history).

## Result (2026-11-29, `results/leadlag.txt`): FAILED
1.27 million trades. Per rule: 2 of 3,696 reach BUILD t >= 3 (BTC -> US30, GBPUSD -> JP225) and both lose in CHECK
2019-22: 0 passes. Every pooled family (8) is negative in BUILD (-0.014R to -0.041R), and so is every group pair except
small crypto / metals cells that do not hold (best: indices -> crypto, 5-day follow, +0.16R t 2.4 in BUILD, +0.04R in
EXAM). Even before the spread (about 0.02R) the pooled result is about zero. A market's big move does not tell the next
days of another market well enough to trade. (An earlier 4-hour version, `bot/strategies/lx_xlead.py`, 400 setups on 2026-11-08,
`results/registry_v2/lx_xl_*.csv`, also failed every one.)
