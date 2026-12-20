# Hunt batch 6 plan (2026-11-26), written before testing

Costs: XM Standard on XM markets (spread + swaps; OILCash added: floor 7 points = 1.3x median recorded M5 spread, no swap);
ETFs 5 bp per side. Pass bars unchanged (trading: t >= 3, beats coin by 0.02R, > half of markets positive, both halves
positive; investing: better Sharpe AND smaller worst drop than buy-and-hold AND CAGR within 1%/yr). Robustness checks only for passes.
Exit-then-reverse rules (3, 5) may re-enter on the same bar the old trade exits (engine allows fill bar = previous exit bar).

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | VWAP + MACD momentum (3oNAwWjmuuo, Quant Tactics) | close crosses above the rolling VWAP (200 bars = qtpylib default; check 50); MACD(12,26,9) crossed above its signal within the last 5 bars and is still above; histogram rising; RSI(14) > 50; tick volume > its 20-bar average; close > EMA200 -> long next open. Mirror short. Exit: 2 closes in a row on the other side of VWAP -> next open; stop 3 ATR(14) from entry | BTC + ETH H4 (video: 8 big coins, Binance) + 11 markets H4 |
| 2 | 1-min gold EMA 50/200 pullback (jI7A8xF14Wg, The Philanthropic Trader) | EMA50 > EMA200: close back above EMA50 after >= 1 close below it -> long next open; stop at the lowest low of the dip (bars since the first close below, max 30); target 1.5R. Mirror short. Variants: (b) skip Asia (signals 03:00-16:59 NY only), (c) b + stop to entry at 1R | GOLD M1 (2026-07 -> 11, ~100k bars) + 10 markets M1; 11 markets M5 (longer) |
| 3 | Bollinger "92%" no stop (jSv-rx8qEv0, Trading Strategy Testing) | daily BB(20, 2): close above upper -> short next open, held until a close below the lower band; close below lower -> long until a close above upper (exit and reverse on the same signal). No stop: results in units of entry ATR(14) (coin same units). Variant: 2 ATR stop | EURUSD D1 (video) + 11 markets D1 |
| 4 | S&P Bollinger + RSI reversal (FHbJi8Qg-js, Trading Steady) | H1: close < lower BB(30, 2) and RSI(13) < 30 -> long next open; target = middle band at the signal bar; stop 1 ATR(14) (original) and 2 ATR (video's final). Long only; variant: mirror shorts on 11 markets | US500 H1 (video: SPY hourly) + US100 + 11 markets H1 |
| 5 | Renko z-score mean reversion (d69TULTp3FQ, TheStopHunter) | Renko bricks built from M5 closes (2-brick reversal). z = (brick close - SMA20) / std20 of brick closes; zMA = SMA20 of z. z crosses above zMA -> long at the next M5 open (signals 07:00-20:59 UK only), exit when z crosses back below (and reverse to short; mirror). Stop: lowest brick low of the last 5 bricks (the turning point). Brick: $0.15 on oil (video), $0.10, $0.05; other markets: same multiple of median M5 ATR as $0.15 on oil. Variant: dual Renko filter, trade $0.075 bricks only in the direction of the $0.25-brick z vs zMA | OILCash M5 (2025-06 -> 2026-11, = video's ~1.5 years on WTI) + 11 markets M5 |
| 6 | Index ROC timing (2kdAJwZOPAI, Markets With Vishesh; audio partly garbled, rule clear) | every 15 trading days: index ROC over N days > 0 -> 100% index, else 100% cash (0% interest, conservative). N not readable in the audio -> 63, 126, 252 days; call it a pass only if 2 of 3 pass the investing bar on SPY | SPY 2000+ (video: Nifty 50 2000-2025), QQQ, EFA as checks |
| - | TluzSLsLu8o | duplicate: SuperTrend flip family (tested; 0.5% stop / 3% target is an exit tweak) | - |
| - | DnzPL25weS4 | not testable: Hindi live stream; the setup is only drawn on charts, no rule spoken | - |
| - | 3sIrL84tNGw | not testable: the "derivative" thresholds are in a paid document; Indian stocks | - |
| - | L--D0On9a2w | not testable: concept intro, no rules | - |
