# Round 98 plan (written 2026-12-06, before any result of this round): central-bank decision drift (copy-trader style)

The user: "check how people trade like copy trade". A survey of long-running real-money copy-trading records (MQL5
Signals, Darwinex) found that most top-subscribed MQL5 signals are grid / averaging, and the long-lived non-grid ones are
mostly gold breakout or trend traders (families already tested). One long record is new to us: Darwinex "THA"
(Thales, ~10 years, G10 FX, ~3-hour holds, ~30% of trades win) trades the first move AFTER central-bank decisions.
Rounds 23-25 tested US data and the Fed only; non-US central banks are untested. Own design, no questions.

## Events and markets (one pair per bank; the Bank of Japan is left out: its release time varies by meeting)
ECB -> EURUSD, Bank of England -> GBPUSD, Bank of Canada -> USDCAD, RBA -> AUDUSD, RBNZ -> NZDUSD, SNB -> USDCHF.
Dates: ForexFactory history (`data/forecasts/ff_hf_cache.csv`, decision rows) to 2025-04-07; after that the banks'
published decision dates collected from the web (`results/round98/cb_2025_26.csv`). The file's clock times are
unreliable (date-only rows, a time-zone shift after 2022), so each decision uses the bank's official release time:
ECB 13:45 Frankfurt (14:15 from July 2022), BoE 12:00 London, BoC 10:00 Toronto (09:45 from 2024 if the price check
below confirms it), RBA 14:30 Sydney, RBNZ 09:00 Wellington (14:00 from 2019), SNB 09:30 Zurich. Check reported: on
how many decision days the biggest 1-minute bar within +-90 minutes falls 0-5 minutes after that time.
XM minute data, New York clock. BUILD 2017-22, CHECK 2023-24, EXAM 2025-26. Today's XM spread (round 27 "today"),
also 1.5 x spread and no costs. Swaps on rollovers. Daily ATR(14) known before the day. $ = R x $33.

## Rule (Thales-style, as their FAQ and record describe it)
- Reaction = the first 15 minutes after the release (open at the release minute to the close 15 minutes later).
- If |reaction| >= x x daily ATR (x = 0, 0.15, 0.30): trade in the reaction's direction, entering at release + 15
  minutes (E15) or + 30 minutes (E30).
- Stop: beyond the reaction's extreme since the release + 0.05 ATR (at least 0.1 ATR from the entry).
- Exits: X1 out after 4 hours; X2 stop to break-even after +1R, out after 4 hours; X3 target 2R, out after 4 hours.
Tries: 2 entries x 3 x x 3 exits = 18, the 6 pairs pooled.

## Works if
BUILD: n >= 150 decisions traded, average R > 0 with t >= 2; CHECK > 0; EXAM > 0; > 0 at 1.5 x spread in all three;
then beats random timing (same pair, side, clock time, stop and exit in ATR units, random NON-decision day +-60 days,
200 draws) in >= 90% in BUILD and in CHECK + EXAM. Verdict "works (backtest)" only if all hold.

## Reported
Per try: decisions a year, win %, average R with / without costs, $ a trade, $ a week, BUILD / CHECK / EXAM; per bank
for the best BUILD try; how often the first 15-minute move keeps going for the next 4 hours.

Tool: `tools/round98.py` -> `results/round98/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-06, `results/round98/results.txt`): FAILED - the move after a central-bank decision is a coin flip
- Decisions: 281 / 89 / 80 (BUILD / CHECK / EXAM) on the 6 pairs. Time check: the biggest 1-minute bar lands 0-5 min
  after the release on 86-95% of BoE / BoC / RBA / RBNZ days, 64% SNB, 40% ECB (the ECB's bigger move is usually its
  press conference). BoC from 2024: 09:45 confirmed (74% vs 0% at 10:00).
- After the first 15 minutes the move keeps going for 4 hours on only 51% of decisions (56% when the first move is
  >= 0.30 daily ATR) = a coin flip.
- Gate: **0 of 18 pass**. All decisions: -$4 a trade in 2017-22, -$1.61 to -$8.00 in 2025-26. Only big first moves
  (>= 0.30 ATR, E15, out after 4 h) stay positive in all three periods (+$1.11 / +$1.94 / +$3.11 a trade, holds at 1.5 x
  spread) but t is only 0.5 / 0.5 / 1.0 on 104 / 46 / 22 trades (17 a year = ~$0.50 a week) -> watch only.
Status: FAILED (backtest). Event dates 2025-26: `results/round98/cb_2025_26.csv` (official bank pages, collected by web
research). `results/round98/*.pkl` must not be committed.
