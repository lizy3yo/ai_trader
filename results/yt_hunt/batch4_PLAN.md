# Hunt batch 4 plan (2026-11-26), written before testing

Costs: XM Standard on XM markets; ETFs 5 bp per side (Yahoo daily, dividends in). Pass bars unchanged.
Investing pass bar: better Sharpe AND smaller worst drop than SPY, CAGR within 1%/yr.
Intraday trading pass bar: t >= 3, both markets positive, both halves positive, beats always-in buy-and-hold per unit of risk.

| # | Video (id) | Rule as coded | Data |
|---|---|---|---|
| 1 | SPY noise-area breakout (AODLb0npbeM, Zarattini/Aziz/Barbon) | day open = 09:30 NY bar open. sigma(t) = 14-day average of abs(price at time t / day open - 1), per time of day. upper = max(open, prior 16:00 close) x (1 + sigma), lower = min(...) x (1 - sigma). Check closes at 10:00, 10:30 ... 15:30: close > upper -> long, < lower -> short (next bar open). Exit at a check when price crosses back below max(upper, VWAP) (long) / above min(lower, VWAP) (short), flat at 16:00. VWAP from tick volume (no real volume on the CFD). Unlevered, plus the paper's sizing (target 2% daily vol, max 4x) | US500Cash + US100Cash M30 2018-05 -> 2026-11 |
| 2 | TQQQ / GLD / BIL thirds, +-30% bands (OSxKaVSvHM4) | start 1/3 each. Month-end: baseline = total / 3; TQQQ or GLD > 130% of baseline -> sell the excess into BIL; < 70% -> top up from BIL (as far as BIL allows); trade at next day's open approximated by the month-end close | 2010-03 -> 2026-11 vs SPY and vs QQQ |
| 3 | ETF momentum rotation (rNo5mcuoCaM, Indian NSE ETFs -> US analog) | month-end score = 1-month + 2-month return; hold top 2 equal weight; a holding is sold only when its rank falls below 4 (top 5: below 8); universe XLK XLF XLE XLV XLI XLY XLP XLB XLU EFA EEM GLD TLT | 2004 -> 2026 vs SPY |
| 4 | Hull Suite + CMO (tv-p66mHftQ) | HMA(9) of hlcc4 turns up (HMA > HMA[2] after not) and close above SMMA(100) and SMA(800) and CMO(200, hlcc4) > EMA20(CMO) -> long next open (mirror short). Stop close -/+ 2 x ATR(50) (NNFX line). 50% off at 1R, stop to entry, rest at 2R | US500Cash M15 (video market) + 10 markets M15 2022-08+ |
| 5 | BB(40, 2.5) breakout + Force Index exit (85aAcgxpiJU) | long only: close crosses above upper band and close > EMA200 -> buy next open; exit next open after EMA55(Force Index) crosses below 0; backup stop 2 x ATR(14) (length/multiple not given) | BTC + ETH H4 (video's 4h; 8h not in the data) + H1, and 11 markets H4 |
| 6 | %B + AO + ADX + EMA stack (Q30QN8dL6fg) | EMA5 > EMA21, EMA50 > EMA200, %B(20, 2) > 0.75, ADX(14) > 15, AO > +2 USD on ETH (scaled: AO > 0.07% of price elsewhere) -> long next open (mirror short); exits fixed % TP/SL 1%/2% (original) and 15%/8% long, 12%/6% short (their in-sample "optimized") | ETH M5 (2025-11+), BTC M5, + 9 markets M5 with the scaled AO |
| 7 | UT Bot (2, 6) + STC (hPWDYDSbIAw) | UT buy signal while Schaff Trend Cycle (cycle 80, fast 27, slow 50) < 25 and rising -> long next open; stop at the lowest low of the last 10 bars (lookback not given); target 1.5R (mirror short above 75 and falling) | ETH M5, BTC M5 + 9 markets M5 |
| - | Mle-qw4PqAs | duplicate: 20-bar breakout (Donchian family); their own test loses after costs | not re-tested |
| - | UlJse8pxyEs | not testable: no rules | - |
| - | 3cv505nvftw (4% rule) | a withdrawal study, not a strategy; recorded as information (not testable as a trading rule) | - |

## Robustness checks (written after the first run, before running them)

Bug found in the first run: in rule 1 the VWAP exit re-entered on the same check (exit and re-entry cancelled out), so "VWAP trail" = "band only". Fixed: after a trail exit only the opposite side may open on that check.

| Candidate | Checks |
|---|---|
| 1 Noise area (US100 looked good, US500 flat) | fixed exit; spread x2; sigma lookback 10 and 20 days; hourly checks only; 15-minute data (2022-08+) with 15-minute checks; long-only and short-only; by year. Pass needs: both markets t >= 2 each or combined t >= 3 with both positive, halves positive, survives spread x2 |
| 3 Momentum top 5 / keep 8 | sub-periods 2004-2014 and 2015-2026; top 3, 4, 6 (keep = top + 3); trade one day late; vs equal weight of the same 13 ETFs (must beat it on Sharpe in both sub-periods to count as momentum, not just diversification) |
| 5 BB(40, 2.5) + Force Index (crypto passed) | BTC and ETH separately; by year; stop 1.5 and 3 ATR; no EMA200 filter; fill one bar late; spread x2; random long entries above EMA200 with the same exits (200 draws) as the baseline it must beat; 8h bars built from H4 |
