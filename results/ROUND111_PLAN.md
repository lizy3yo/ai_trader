# Round 111 plan (written 2026-12-20, before any result of this round): riskier TRADES, not just bigger bets

User: "no what i meant is take riskier trades". So: chase strength, tight stops, quick re-entry, stacking units, no fixed target.

## New trades (BTC + ETH pooled; gold apart), bars 30m / 1h / 4h, buy and sell sides apart
Entries at the bar's close, filled at the next open (sell = mirror):
- KELT close crosses EMA24 + 2 ATR; BRK close crosses the prior 20-day high; SPIKE one bar closes more than 2 ATR above the last close.
Styles (all leave when a bar closes back across EMA24):
- T05 stop 0.5 ATR; T1 stop 1 ATR; RE stop 1 ATR and, when stopped while the trend holds, back in at the next new closing high (up to 5
  tries); PYR stop 1.5 ATR, one more unit at each further +1 ATR close, up to 4 units, all stops move up to the newest unit's stop.
3 entries x 3 bars x 4 styles x 2 sides x 2 markets = 144 tries. Stops under 3 spreads are skipped. One campaign at a time per coin.
Pass = per campaign: 2017-22 n >= 100, avg > 0, t >= 2; 2023-24 > 0; 2025-26 > 0; all > 0 at 1.5x spread; beats >= 90% of random start
times (same side, style and holding time) in 2017-22 and in 2023-26. With 144 tries about 3 could reach t >= 2 by luck alone.
Also used: C30 = round 28's crypto 20-day breakout, 0.25-ATR stop, 30R target (already passed, bumpy).

## Money (same simulator as round 110: real lots, compounding, one-year odds from 2017-22 and 2023-26 blocks)
Packages: OLD = round 110's choice; C30; each passer alone; OLD + C30; OLD + all passers (best average $ per entry type in 2017-22 only);
OLD + both. Risk 1 / 2 / 5 / 10% per unit. Start $500 and $1,650.
Choice rule: bust <= 10% in both pools, then the highest middle year in the worse pool. Built only if it beats OLD at 5% by that rule.
Report month by month in $ too. Tool: `tools/round111.py` -> `results/round111/results.txt`.

## Result (2026-12-20; `results.txt`, `robust.txt`, `asbuilt.txt` in `results/round111/`): the riskier trades have an edge, but do not beat round 110
- **17 of 144 pass the gate (about 3 expected by luck alone), 14 of them also beat random starts.** All are BUYS; no sell setup passes the gate.
- **Crypto 4h re-entry trades** (1-ATR stop, back in after a stop-out), avg R per campaign 2017-22 / 2023-24 / 2025-26: momentum push +1.83 / +1.70 /
  +0.80, 20-day breakout +2.26 / +1.96 / +1.10, spike chase +1.51 / +1.50 / +0.25.
- **Check after the results (`tools/round111b.py`):** all nine variations (easier / harder entry, other stops, other exits, worse fills, shifted bars) stay
  positive in all periods for these three. Spike chase is the weakest: 2023-26 is about +9R without its best 5 trades.
- **Gold 30-minute spike** passed the gate but loses in 2023-24 with 0.02% worse fills a side -> dropped.
- **Choice rule on research trades:** OLD + NEW + C30 at 1% ($3,771 in the worse pool vs OLD at 5% $3,483). Not built like that: gold spike failed the check, and
  C30 enters mid-bar, which needs a different bot. These two changes were made after seeing the results.
- **As built (six bold bots, the bot's own backtester; 91-97% of research trades taken):** by the same rule round 110's setup at 5% stays best ($1,650: worse pool
  $4,326). Bold alone does best at 2%: one year 2017-22 pool middle $2,890, double 47%, down 32%, bust 1%, drop 48%; 2023-26 pool $3,523, double 52%, down 28%,
  bust 3%, drop 56%. At 5% bust is 35-43%. Replay 2025-01 to Nov 2026 at 2%: $1,650 -> $1,857 with an 85% drop. $500 at 2%: $705 / $1,090, replay $677.
- **Month by month at 2% ($1,650):** up 37%, middle -$137, usual -$244 to +$626, best +$5,946, worst -$508, 9 of 46 months +50% or more, up to 9 months without a win.
- **Built:** `bot/strategies/lt_bold.py`, six `config_bold_*.yaml` (magics 620111-620116, 2%), `run_bold.bat`. Live bots unchanged.
Status: READY FOR DEMO as the bolder option, not started. By the numbers round 110 is the better bet.
