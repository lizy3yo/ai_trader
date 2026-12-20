# Market Reader: an adaptive day trader that reads the open and picks buy / sell, follow / fade (written 2026-11-29, before any result)

User: "what we are doing right now is investing rather than trading ... analyze the market live and tailor the best
entry ... adapting to the market whether you will buy or sell". This is the Market Profile method of reading the open
(J. Dalton, "Mind Over Markets"; the open-type playbook used by floor and prop traders): the first 30 minutes of the New
York cash session show who is in control, and the day type decides both the direction AND the style.

## Facts the bot reads at 10:00 New York (all known by then)
Prior session (09:30-15:55) high PDH, low PDL, close PDC; ATR = 14-session average range (through yesterday);
today's open O; opening range ORH / ORL = high / low of 09:30-09:59; C30 = the 09:59 close; position
P = (C30 - ORL) / (ORH - ORL); width W = (ORH - ORL) / ATR.

## The playbook (first matching case, at most one trade a day)
A. OPEN-DRIVE, follow: O above PDH (gap out of yesterday's range) and the first 30 minutes drive the same way
   (C30 > O and P >= 0.75) -> BUY at the 10:00 open; stop ORL. Mirror: O below PDL, C30 < O, P <= 0.25 -> SELL, stop ORH.
B. GAP REJECTED, fade: O above PDH but the first 30 minutes reject it (C30 < O and P <= 0.25) -> SELL at 10:00; stop
   ORH; target PDC (the gap fill). Mirror for a gap below PDL -> BUY, stop ORL, target PDC.
C. QUIET INSIDE OPEN, breakout: O inside [PDL, PDH] and W < 0.25 -> after 10:00 a stop order at ORH (buy) and at ORL
   (sell), first touch fills (bot fill: next minute open), stop at the other side of the opening range.
Common: exit at 15:55 if not stopped / at target; stop distance below 0.1 x ATR -> no trade, above 1 x ATR -> capped at
1 x ATR. Each trade risks the same $10 (1R = $10). XM minute data with the recorded spread (longs buy the ask, shorts
pay the spread on exit and on the stop), a stop and target in the same minute count as the stop.

## Markets
Gate markets: US100 and US500 (the only indices where the New York open showed an edge). Shown for information: US30, GER40
(its own 09:00-17:25 Berlin session and 09:00-09:29 opening range).

## Pass (all needed, fixed now; one combined system, no tuning)
On BOTH US100 and US500, the combined playbook (A+B+C):
- BUILD 2017-22: per-day t >= 3 and average >= +$0.50 a trade;   - CHECK 2023-24: average > 0 and t >= 1.5;
- EXAM 2025-26 (looked at once): average > 0;
- robustness: with the thresholds moved (0.75/0.25 -> 0.67/0.33, W < 0.25 -> W < 0.33) BUILD stays positive, and with
  double spread BUILD stays positive.
Each case A, B, C is also printed on its own (information, not a gate). A pass is shown in dollars a month at $10 risk.
Tool: `tools/market_reader.py` -> `results/daytrade/market_reader.txt`.

## Result (2026-11-29, `results/daytrade/market_reader.txt`): FAILED (US100 and US500 both fail gate 1)
Combined playbook, dollars a trade at $10 risk (BUILD / CHECK / EXAM): US100 +$0.61 / +$1.88 / +$0.82 (BUILD t 1.0),
US500 +$0.95 / +$2.06 / +$0.50 (t 1.6). Positive but too weak: about 5-7 trades a month, ~$5-8 a month at $10 risk.
- A open-drive (follow): the strong piece in 2017-22 (+$2.10 US100, +$2.17 US500, t 2.3-2.4) and 2023-24, but 2025-26
  US500 -$1.45 a trade; it overlaps the breakout bot's best days (gap + drive = an early breakout). Not adopted; noted.
- B gap rejected (fade to the gap fill): wins 56-61% of the time but averages near $0 (US100 2017-22 -$1.00).
- C quiet inside open -> opening-range breakout: loses 2017-22 on both.
- GER40 / US30 (information): positive 2017-22 only.
Reading the open by Market Profile rules picks the direction about as well as the plain breakout, not better.
