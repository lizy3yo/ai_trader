# Round 106 plan (written 2026-12-11, before any result of this round): news fundamentals + technicals ("macro momentum")

User: "how about something like the news ... tailor something that will give us an edge ... technical analysis,
fundamentals". Already tested (WHAT_WORKS 3b, round 98): trading the release spike, the 15-minute surprise move,
pre-release straddles, Fed wording, central-bank decision drift -> no edge except speed (not usable). NOT yet tested:
the SLOW fundamental edge - a country whose data keeps beating forecasts for weeks sees its currency keep rising
(economic-surprise momentum, the idea behind "macro momentum" funds). Held for a week at a time, so speed and
spread matter little.

## Data
ForexFactory history `data/forecasts/ff_hf_cache.csv`: High + Medium impact events with actual and forecast,
USD EUR GBP JPY CHF CAD AUD NZD, 2007 -> 2025-04-07. Times converted to New York.
- Surprise z = (actual - forecast) / standard deviation of that event's PAST surprises (>= 6 earlier, no look-ahead),
  clipped to +-3; sign flipped where ForexFactory says "'Actual' less than 'Forecast' is good for currency" (e.g.
  unemployment); events with "no consistent effect" dropped.
- Currency score = sum of its z over the last N days. Pair score = base score - quote score (EURUSD = EUR - USD,
  USDJPY = USD - JPY ...). Gold score = - USD score (strong US data = strong dollar = weaker gold).
**Data gap:** no forecasts after 2025-04-07, so the EXAM period (2025-26) cannot be tested now. If a version passes
BUILD + CHECK + random, the next step is to get 2025-26 calendar data (needs the user's OK to download) and run the
exam once on that version only.

## Rules (daily bars from 17:00 New York; weekly)
At each Friday close: for every market, side = sign of its score; enter at the next open (Sunday evening), hold
to the next Friday close; 3 x daily ATR(14) stop on the minute path. One position per market a week.
- Window N: 30 / 60 / 90 days.
- Strength: T0 any score; T1 only when |score| >= the median of its own past |scores| (strong weeks only).
- Technical confluence: C0 none; C1 price on the same side of the daily EMA50; C2 20-day price change agrees.
- Controls (no news): TECH50 = side of EMA50 alone; TECH20 = 20-day change alone (same weekly hold and stop).
Tries: 3 x 2 x 3 = 18 news versions + 2 controls = 20 per group (FX = 7 majors, GOLD), 40 in all.

## Gate
Today's XM spread + 1.5 x check; swaps. $ = R x $33 a trade (x 0.30 for the $500 x 2% account).
BUILD 2017-22: n >= 100, avg > 0, t >= 2; CHECK 2023-24 > 0; > 0 at 1.5 x spread in both; beats random entries
(same side and hold, +-60 days) >= 90% in BUILD and in CHECK; must beat its own technical-only control.
Gold pass must also add money to the gold bot rule. EXAM 2025-26 = later, one shot, after new data.
Tool: `tools/round106.py` -> `results/round106/results.txt`. Live bots and the dashboard are NOT touched.

## Result (2026-12-11, `results/round106/results.txt`): FAILED - 0 of 36 news versions pass
- Data fix before any result: the ForexFactory clock is unreliable (NFP showed 15:30 Thursday), so each release is
  counted as known at 17:00 New York on its release date (208 of 214 NFPs fall on Friday as they should); surprises
  scaled by the median size of the last 24 releases (the 2020 COVID misses no longer swamp later ones).
  22,884 surprises used, 2007 -> 2025-04-04.
- **FX:** every news version loses in 2017-22 (-$0.70 to -$1.58 a trade, t -0.9 to -3.1); 2023-24 about zero
  (-$1.44 to +$1.10). News beats the chart-only control (EMA50 -$1.65, 20-day -$1.35 a trade) but is still a loss.
  Trading the opposite way would not help: costs are about $1 a trade both ways.
- **Gold:** about zero in 2017-22 (-$3.07 to +$1.66 a trade) and negative in 2023-24 (-$5.91 to -$0.19).
- Chart confluence (EMA50 / 20-day agreeing) does not turn any version positive.
Status: FAILED. Economic surprises are priced in fast (round 3: within 15 minutes) and leave no weekly drift for
retail. No exam data needed. Live bots untouched. `results/round106/trades.pkl` not for git.
