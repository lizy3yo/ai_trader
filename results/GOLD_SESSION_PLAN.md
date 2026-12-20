# Gold by session: does gold rise in Asia / London hours and not in New York? (written 2026-11-29, before any result)

User: "Keep searching". Studies of gold prices report that most of gold's long-run gain came outside US trading hours
(overnight / Asia / London), while the New York session added little or lost (the "gold overnight drift"). Not yet tested
here: the scalping rounds held trades only inside one New York day, and the hour-of-day family never held across the
evening. A window from 18:00 to 08:00 New York time does NOT cross the 17:00 rollover, so it pays no swap.

## Rule (GOLD, XM minute data with the recorded spread, 2017-2026)
Buy at the first minute of the window (ask), sell at its last minute (bid). One trade a day, Monday-Friday sessions.
Windows (New York time): A 18:00-03:00 (Asia), B 18:00-08:00 (Asia + London), C 03:00-08:00 (London),
D 20:00-03:00 (Asia without its thin first two hours), E 08:00-16:55 New York session SHORT (the mirror).
Each with and without a filter "gold above its 200-day average" -> 10 setups.
Disaster stop 1 x ATR(20, daily); R = profit / that stop, so 1R = $10 at 2% of $500.

## The control (gold rose ~3x in 2017-2026, so any long hold looks good)
A window must beat gold's own drift: its average R must be above the average R of holding gold long for the same number
of hours at random times of the day (same years, same cost), in BUILD, CHECK and EXAM.

## Pass (all needed)
BUILD 2017-22: per-day t >= 3 and beats the drift; CHECK 2023-24: average > 0, t >= 1.5, beats the drift;
EXAM 2025-26 (once): average > 0 and beats the drift. 10 setups -> chance passes well under 1.
Tool: `tools/gold_session.py` -> `results/gold_session.txt`.

## Result (2026-11-29, `results/gold_session.txt`): FAILED, 0 of 10
In dollars at $10 risk a trade: every window loses in 2017-22 (Asia 18-03 -$0.06, London 03-08 -$0.22, New York short
-$0.30 a trade) and gains in 2023-26 only because gold rose in every hour of the day then (random hours also +$0.18 to
+$0.56 a trade). Closest: Asia 18:00-03:00 beat random hours in 2023-24 (+$0.34 vs +$0.18) and 2025-26 (+$0.44 vs +$0.18)
but lost in 2017-22. No session edge in gold on XM prices once its bull market is taken out.
