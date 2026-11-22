# Deep dive plan (2026-11-22): fast scalping for $10-20/day, and news with ForexFactory (60%+ wins)
Written before any result of this round.

## A. Scalping: can it make $10-20 a day on XM Standard?
Past rounds tested every scalping / M1 / M5 / tick rule we could find; all lost. This part explains WHY with
numbers, so the answer does not depend on any one strategy:
- A1 **Cost wall**: real bid/ask spreads from the tick files (`data/ticks/`, Jul-Nov 2026, 7 markets), by
  hour of the New York day, vs the typical 1-minute and 5-minute move (`data/*_m1.csv`). Break-even win
  rate of a 1:1 scalp = (1 + spread / stop) / 2.
- A2 **Random scalps**: random entries with a 1:1 stop/target of 1, 2, 3 x the bar ATR on M1 and M5, at
  the cheapest hours: how much is lost per trade to costs alone (= the edge a scalper must beat).
- A3 **Dollars per day**: what account size $10-20/day needs with (a) a scalper that beats costs by a
  realistic margin and (b) the proven bots (`results/scaling.json`).

## B. News with ForexFactory: 60%+ winners with real profit
- Data: ForexFactory history (Hugging Face snapshot, 2016 -> 2025-04-07) of every **high-impact** event for
  USD, EUR, GBP, JPY, CAD, AUD, NZD, CHF with actual and forecast. ForexFactory's own "usual effect"
  text says whether a higher number is good for the currency (unemployment, claims = lower is good).
- Surprise z = (actual - forecast) / robust spread of that event's surprises (2016-2024).
- Release time: the FF clock is unreliable, so each event's release minute (NY time) = the M15 slot with
  the largest average reaction across all its dates (one fixed time per event name, not per day).
- Markets: the event currency's USD pair (EURUSD, GBPUSD, AUDUSD, NZDUSD, USDCAD, USDJPY, USDCHF);
  USD events trade all 7 pairs + GOLD. Direction = the surprise's "good for the currency" side.
- Charts: M15 (2022-08 -> 2025-04): entry at the open of the bar after the release bar (15 min after).
- Rules (each with stop/target grid SL in {1, 2, 3} x M15 ATR and target in {0.5, 1, 2} x SL, max 2 h):
  1. follow the surprise when the first bar CONFIRMS it;
  2. follow the surprise when the first bar went AGAINST it (misread);
  3. big surprises only (|z| >= 1.5), follow;
  4. small surprise but huge first bar (|z| < 0.5, bar > 3 ATR): fade.
- Costs: recorded spread (or today's, whichever is wider); a 2x spread stress is reported too.
- Search: 2022-08 -> 2024-06. Final exam (one try): 2024-07 -> 2025-04-07.
- Pass: t >= 3 counted per EVENT (not per market), win rate >= 60% AND average profit > 0 after costs,
  both halves positive, and positive in the exam.
