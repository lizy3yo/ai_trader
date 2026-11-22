# News study plan (2026-11-22), written BEFORE any news result was seen

Question from the user: big US news moves markets every week; can we find an edge (not 100%, just an edge)?

## Events (official dates, `data/news_events.csv`)
- **NFP** jobs report, 08:30 ET (BLS archive), **CPI** inflation, 08:30 ET (BLS archive),
  **FOMC** rate decision, 14:00 ET (Federal Reserve calendars). 2011–2026.
- Data clock check (done before this plan): the release spike sits exactly at 08:30 / 14:00 NY on all 11
  markets from **2016**; forex 2011–13 is 1 hour early and gold/indices before 2013/2016 are unreliable.
  **So the study uses 2016-01 → 2026-11 only** (H1: ~125 NFP, ~125 CPI, ~85 FOMC; M15 from 2022-08).

## Markets
Standard universe: 7 FX majors, GOLD, BTCUSD, US500Cash, US100Cash. Real XM spreads (the bar's recorded
spread or today's spread, whichever is wider) and swaps; a stress run with 2x spread on news trades.
Results in units of the previous day's daily ATR (1.0 = one normal day's range).

## Tests
1. **Size**: how much bigger the release bar, the event day and the event week are than normal.
2. **Pre-event drift**: buy at 16:00 the day before, sell just before the release (13:55 FOMC / 08:25 NFP,
   CPI). Known academic "pre-FOMC drift" in US stocks (Lucca & Moench 2015) - does it still exist?
   Long only for indices; both directions reported for the rest. Baseline: same clock window on all other days.
3. **Follow the first move**: direction of the release bar (H1: the 08:00 / 14:00 bar; M15: the 08:30 /
   14:00 bar); enter at the next bar's open in that direction; exit at 16:00 NY. Stop = the other end of
   the release bar (A); no stop, exit 16:00 (B).
4. **Fade the first move**: the opposite trade, exit after 1 hour and at 16:00.
5. **30-minute breakout (M15)**: range of the first 30 minutes after the release; trade the first break
   of that range, stop at the other side, exit 16:00.
6. **News filter for the proven bots**: S&P dip-buyer and gold trend trades (whole history replay,
   2016+): trades held over an event day vs not. Would skipping news days help?

## Pass rules (unchanged)
Luck score (t) >= 3 pooled, better than the baseline, positive in most markets and both halves of
2016-2026. A pass goes to the demo forward test; nothing here is traded with real money first.
Many variants are tested, so a single t of 2-3 is treated as noise.
