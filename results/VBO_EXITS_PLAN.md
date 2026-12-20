# Breakout Pro: tailoring the trade management of the Nasdaq / S&P breakout (written 2026-11-29, before any result)

User: "keep tailoring a strategy ... use your own capability". The volatility breakout (US100, US500; open +/- 0.5 x
yesterday's session range, one trade a day, stop at the 09:30 open, flat 15:55) is the only intraday rule that passed.
Its ENTRY has been pushed hard (11 indices, k 0.3-0.7, re-entries, 9 day filters). Its EXIT never was: it holds to the
stop or 15:55. Trade management is the classic place a professional adds edge, so this round tailors only the exit.

## Entry (unchanged, realistic fill)
Same as `tools/vbo_multi.py` with the bot fill (next minute open after the touch, longs pay the spread), XM minute
data with the recorded spread, sessions 09:30-15:55 New York. Every trade risks the same $10, so results are compared
in dollars a trade at $10 risk (1R = $10). If a stop and a target fall in the same minute, the stop is assumed.

## Exit variants (12, fixed now)
1. BASE: stop at the open, flat 15:55 (today's bot)
2. BE1: move the stop to entry once price reaches +1R
3. TP1: take profit at +1R    4. TP2: at +2R    5. TP3: at +3R
6. TRAIL1: trailing stop 1R behind the best price (never looser than the first stop)
7. TRAIL_AFTER1: same trail, switched on only after +1R
8. HALF: stop at half the distance (entry -/+ 0.5 x the open-stop distance): size doubles for the same $10
9. HALF_TP2: half stop + take profit at +2R (of the new risk)
10. TIME12: flat at 12:00     11. TIME14: flat at 14:00
12. VWAP: exit at the next minute's open when a minute closes on the wrong side of the session VWAP (tick volume)

## Pass (all needed, fixed now)
Periods BUILD 2017-22, CHECK 2023-24, EXAM 2025-26.
- On BOTH US100 and US500, in EACH period, the variant beats BASE on average $ a trade AND on risk-adjusted return
  (average / sd x sqrt(trades a year)); BUILD per-day t >= 3;
- the winner must stay above BASE with double spread on both indices.
12 variants x 2 indices, 3 periods each: pure-chance passes well under 1.
Tool: `tools/vbo_exits.py` -> `results/daytrade/vbo_exits.txt`. A pass is shown in dollars a month on $500 at 2%.

## Result (2026-11-29, `results/daytrade/vbo_exits.txt`): FAILED, 0 of 11 exits beat BASE on both indices
Dollars a trade at $10 risk (BUILD / CHECK / EXAM). US100 BASE +$1.10 / +$1.40 / +$0.90; US500 BASE +$0.71 / +$0.64 / +$1.00.
- Profit targets cut the big trend days: TP1 US100 +$0.38 in 2017-22; TP2/TP3 about equal to BASE on US100 but worse on US500.
- Breakeven, trailing stops, time exits (12:00 / 14:00) and a VWAP exit all lower the average on at least one index/period.
- Half-size stop (double position): US100 2023-24 +$2.65 but 2025-26 +$0.89 and US500 worse; with double spread it loses.
Conclusion: the plain "hold to 15:55" exit is already the best; the edge is a few big trend days a month, and any
earlier exit gives them away. Keep the bot as it is.
