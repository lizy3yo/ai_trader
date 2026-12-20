# Breakout Pro 2: hold the strong winners overnight (written 2026-11-29, before any result)

Why: `VBO_EXITS_PLAN.md` showed every early exit loses money; the breakout lives on trend days that run to the close.
Index trend days that close at the high (low) are reported to carry on into the next morning (closing-strength
momentum + the index overnight drift). So: instead of closing at 15:55, keep a winning breakout open overnight when the
day closes strongly in its direction.

## Rule (US100, US500; the bot-fill breakout of `tools/vbo_exits.py`, BASE exit)
At 15:55, if the trade is still open AND in profit, and the 15:55 price sits in the top 20% of the day's 09:30-15:55
range (bottom 20% for a short), HOLD; otherwise close as today. The first stop stays in force overnight (checked on all
XM minutes). XM swap charged/credited per night (US100 long -4.48%/yr, short +0.65%/yr of price; US500 -1.32% / +0.19%;
Friday counts 3 nights). Variants (4):
- H1: strong close, exit at the next session's 09:30 open
- H2: any winning open trade (no strength test), exit at the next 09:30 open
- H3: strong close, exit at the next day's 10:00
- H4: strong close, keep the first stop and exit at the next day's 15:55

## Control (the indices drift up overnight anyway)
The overnight leg of held trades must beat the same leg taken on EVERY breakout day in the trade's direction
(unconditional), in each period.

## Pass (all needed, fixed now)
On BOTH indices, in BUILD 2017-22, CHECK 2023-24 and EXAM 2025-26: the full system beats BASE on average $ a trade AND
on risk-adjusted return; the held leg's average is > 0 and beats the control; BUILD t of the held leg >= 2;
still beats BASE with double spread. 4 variants x 2 indices.
Tool: `tools/vbo_overnight.py` -> `results/daytrade/vbo_overnight.txt`.

## Result (2026-11-29, `results/daytrade/vbo_overnight.txt`): FAILED, 0 of 4
The overnight leg of held winners is noise: t between -1.5 and +1.6 in every period, and it does not beat holding every
breakout day overnight (the control). Example US100 strong-close hold to the next open (H1): +$0.40 / -$1.24 / -$0.05 a
held trade (BUILD / CHECK / EXAM). Holding winners overnight adds swap and gap risk without adding money. Keep 15:55.
