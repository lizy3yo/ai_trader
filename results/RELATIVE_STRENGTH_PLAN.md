# Relative strength: currency strength and cross-market ranking (written 2026-11-28, before any result)

User: "find another strategy; it can be a day trade, 15m, 1h, 4h, etc." Every rule tested so far looks at one market at
a time. This family compares markets with each other (never tested here: the tested list has only monthly stock / ETF
momentum). Popular as the "currency strength meter" and backed by FX momentum / reversal studies.

## Universes
U1 currency strength: the 8 currencies USD, EUR, GBP, JPY, CHF, CAD, AUD, NZD, measured through the 7 USD majors
(EUR strength = EURUSD move, JPY strength = minus the USDJPY move, USD = 0 as the reference), each move in units of that
pair's ATR(14). Trade "long the chosen currency, short the other": one leg if USD is one of them, else two legs (e.g. long
GBP / short JPY = long GBPUSD + long USDJPY).
U2 cross-market: EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, AUDUSD, NZDUSD, GOLD, BTCUSD, US500Cash, US100Cash, each market's
move in ATR(14) units; long one market, short another.

## Rule grid
Bars (XM 1-minute data, server time; only times when every member has a bar): 15m, 1h, 4h, D1.
Lookback L = 1 / 4 / 12 / 24 bars. Hold H = 1 / 4 / 12 bars, then rebalance (positions re-ranked every H bars).
Direction: follow (long the strongest, short the weakest) or fade (long the weakest, short the strongest).
Size: top-1 vs bottom-1, or top-2 vs bottom-2. 2 x 4 x 4 x 3 x 2 x 2 = 384 configs.
Entry at the next bar's open, exit at the open after H bars. Costs: XM recorded spread on every leg (buy at the ask),
XM's current swap for every 17:00 NY rollover held (long or short rate; FX / gold triple Wednesday, indices triple Friday,
BTC every night). Result per trade R = the legs' profit in ATR units / (number of legs x 1.5) (each leg sized as if it had
a 1.5-ATR stop).

## Gates
G1 BUILD 2017-22: >= 250 trades, average >= +0.05R, per-day t >= 3, >= 4 of 6 years positive.
G2 CHECK 2023-24: average >= +0.03R, per-day t >= 1.5.
G3 EXAM 2025-26, once, best 5 G1 + G2 by CHECK t: average > +0.03R, per-day t >= 2, half the months positive, and still
positive with double spread. Luck: 384 configs -> about 0.5 would clear t 3 by chance.

## Result (2026-11-28, `tools/relative_strength.py score` -> `results/relstr/score.txt`): FAILED, G1 0 of 384, no exam
Best BUILD average per universe and bar size (after spread + swaps):
| | 15m | 1h | 4h | D1 |
|---|---|---|---|---|
| U1 currency strength | -0.228 | -0.084 | -0.042 | +0.019 |
| U2 cross-market | -0.295 | -0.087 | -0.075 | -0.019 |
Only one of 384 setups is positive in 2017-22 (currency strength, daily, 12-day lookback, fade, hold 12 days: +0.019R,
t 0.2, and -0.140R in 2023-24). Following the strongest and fading it both lose: there is no relative-strength edge here.
Before the spread (information only, swaps kept): fading the last bar's strongest vs weakest currency on 15-minute bars is
very consistent (t 23, +0.024R, ~600 trades a month; 1-hour t 6.3, +0.013R), the cross-market version similar on 15m
(t 7.9). But the edge is ~0.04 ATR a trade against a spread of ~0.15-0.3 ATR per leg: the same short-term bounce found on
5-minute bars, again too small to pay XM Standard's spread. 4-hour and daily: nothing even before costs.
