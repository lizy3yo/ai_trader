# Breakout Pro 3: the same index breakout in the other sessions (written 2026-11-29, before any result)

The US100 / US500 breakout passes in the New York cash session only. XM's index CFDs trade almost 24 hours, so the
same rule could add independent trades if it also works when Europe or Asia opens. Rule unchanged (`tools/vbo_multi.py`:
session open +/- 0.5 x the previous same-session range, stop at the session open, flat at the session end, one trade
a session, bot fill, XM minute spread). Sessions (New York time):
- Europe: 03:00-09:25        - Asia: 20:00-02:55 (Tokyo open to Europe)
on US100 and US500 -> 4 tests.

## Pass (fixed now, same as `VBO_EXPAND_PLAN.md` plus a BUILD bar)
Per-day t >= 2 over 2017-2026, average > 0 in BUILD, CHECK and EXAM, bot-fill average > 0, BUILD t >= 2.
Output: `results/daytrade/vbo_multi_sessions.txt`.

## Result (2026-11-29, `results/daytrade/vbo_multi_sessions.txt`): FAILED, 0 of 4
Dollars a trade at $10 risk: US100 Europe -$0.23 (2017-22 -$0.46), US500 Europe -$0.55, US100 Asia -$0.55 (2017-22 -$1.20,
t -3.9), US500 Asia -$0.28. Asia made money only in 2025-26 (+$1.3 a trade), lost before. (Asia used Tokyo 09:00-15:55,
about 19:00/20:00-02:55 New York, so the session does not cross midnight.) The breakout edge belongs to the New York
cash open, where the big institutional orders arrive; it does not carry to the other sessions.
