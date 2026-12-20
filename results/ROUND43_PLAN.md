# Round 43 plan (written 2026-12-01, before any result): the Market Profile "80% rule"

A classic day-trading rule (Dalton, "Mind over Markets"): if the day opens outside yesterday's value area (the price zone
holding 70% of yesterday's volume) and price then comes back inside it and holds, it tends to travel to the other side
of the value area. Volume-profile levels were part of the YouTube hunt, but not this entry. Own design, no questions.
Markets: GOLD, 7 FX majors, BTCUSD, ETHUSD (XM minute data with tick volume; days = 17:00-New-York days).

## Rule
- Yesterday's profile: price bins of 1/50 daily ATR; each minute's tick volume goes to its typical price (H+L+C)/3.
  POC = busiest bin; value area = grow from the POC, always adding the busier neighbouring bin, until >= 70% of volume.
- Today opens above the value area high (VAH) or below the value area low (VAL).
- Re-entry: **R2** = two consecutive 30-minute closes inside the value area; **R1** = one 30-minute close inside; only in
  the first 12 hours of the day, first signal only.
- Trade at the next minute's open toward the other side: opened above -> sell, target VAL; opened below -> buy, target
  VAH. Stop 0.25 daily ATR beyond the edge it came back through (VAH for sells, VAL for buys), one spread further.
  Exit at the day's end (16:59 NY) if neither is hit. Skip if the stop is under 3 spreads or the target is closer than 0.5R.
- 1R = the distance to the stop; $ = R x $33; today's XM costs; stop wins ties.
Candidates: 2 re-entry rules x 3 groups (FX, GOLD, CRYPTO) = 6.

## Pass (each candidate) - as round 42
1. BUILD 2017-22: >= 100 trades, average >= +0.05R, monthly t >= 2.0, >= 4 of 6 years up, more than half of the group's
   markets positive, beats >= 95% of 200 random-timing draws (same side, same stop and target in ATR, same day end, random
   day within +-60 days at the same clock time).
2. CHECK 2023-24: average > 0 and monthly t >= 1.0; at 1.5 x spread the BUILD and CHECK averages stay > 0.
3. EXAM 2025-26: average > 0 and $/month > 0.
Tool: `tools/round43.py` -> `results/round43/results.txt`.

## Result (2026-12-01, `results/round43/results.txt`): 0 of 6 pass
The 80% rule loses almost everywhere: FX -0.10 to -0.14R a trade in every period (-$77 to -$137 a month, 0 of 7 markets
up in 2017-22); crypto -0.12 / -0.17R in 2017-22 and ~-0.04R later; gold -0.03 to -0.10R in 2017-22, +0.02 / +0.09R in
2023-24, -0.09 / -0.10R in 2025-26. Never better than random timing in 2017-22 (2-63%). Status: FAILED.
No bot written, live bots NOT changed.
