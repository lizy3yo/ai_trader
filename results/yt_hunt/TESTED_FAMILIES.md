# Rule families already tested (2026-11-26) - a video whose rule falls in one of these is a DUPLICATE

Source: results/WHAT_WORKS.md (rounds 16-25 and hunt batches 1-17). "Same family" = same entry idea; a different
indicator length, timeframe or market alone does not make a rule new. A new EXIT on a tested entry is still a duplicate
unless the video's own claim rests on that exit.

## Passed (still note them if a video repeats them)
- S&P 500 short-term dip buying: RSI(2)/RSI(3)/Connors RSI < x, 3 down closes, Turnaround Tuesday, close below a short
  band / N-day low on SPY/QQQ, Volume RSI, IBS low close
- Crypto trend breakouts on BTC/ETH 4h: Bollinger(40,2.5) breakout + Force Index exit; Keltner EMA24 +-2 ATR breakout,
  middle-line exit
- Crypto Keltner pyramiding: one add-on unit at +2 ATR (rounds 20-21: follow-up pass, more money at equal drawdown in
- Crypto 20-day breakout with a 0.25-ATR stop and a 30R target (round 28: pass, very bumpy - 46-loss streak, drop > account at $33)
- Gold 1:1 bet on a neural-net direction call (round 31: passes the gate but no better than always buying gold in 2025-26; 0.01 lot risks ~$81 -> watch)
- Crypto Keltner on 2h / 6h / 8h bars (round 46: pass, but the same edge as the live 4h bots, corr 0.84-0.97)
- Crypto second leg on 2h / 6h / 8h bars (round 51: pass; 2h $71 / $63 / $29 a month; correlated with the live crypto bots)
- Crypto second leg on 1h / 30m bars and third leg at +4 ATR (round 53: pass; 30m $108 / $53 / $61 a month, median hold 11 h; round 54: 2h neighbours robust)
- Crypto second leg as its own bot (round 26: follow-up pass; same trades as the pyramiding add-on, alternative to the Keltner bots)
  2017-22 / 2023-24 / 2025-26)
- TLT / Treasury end-of-month long (last 4-7 trading days)
- Static portfolios (90/10, 60/40, permanent, all-weather, golden butterfly, 3-fund), walk-forward max-Sharpe portfolio,
  monthly index investing / DCA
- Risk parity with a 10% volatility target (SPY/TLT/GLD, batch 18)

## Failed
- Indicator signals and crosses: RSI (levels, cross 50, divergence, pullback, multi-timeframe), MACD (cross, zero line,
  + 200 EMA, "anti"), Stochastic / StochRSI, CCI / double CCI, Williams %R, ADX/DMI, Parabolic SAR, SuperTrend (single,
  3x, + EMA, + Ichimoku, DEMA), Ichimoku, Heikin Ashi (+ MFI, + Stoch), Alligator / fractals / AO, Hull, KAMA, T3,
  EMA/SMA crosses (9/21, 10/34, 20/50, 50/200, golden cross, 200-day filter), MA pullbacks (8/13/21, 20 MA Velez,
  EMA ribbons/stacks), Bollinger (band-to-band, re-entry, squeeze, + RSI), Keltner mean reversion, TTM / Squeeze Momentum,
  Donchian / Turtle breakouts, Chandelier exit, SSL / UT Bot / QQE / Waddah / Laguerre / Follow Line / Range Filter combos,
  VWAP (bounce, bands, + MACD, + EMA), Volume / volume profile / order flow / CVD proxies, pivot points, linear regression
  channels, Renko z-score
- Price action: ICT / SMC (order blocks, FVG, liquidity sweeps, silver bullet, AMD, Judas, premium/discount, BOS/CHoCH),
  Candle Range Theory, Turtle Soup, Wyckoff spring, swing failure pattern, supply & demand, support/resistance,
  break-and-retest, market structure, Fibonacci (golden zone, 0.618, 0.88), Elliott Wave, candlestick patterns (engulfing,
  hammer, doji, inside bar, marubozu, 3-line strike type), chart patterns (triangles, flags, double tops), big-candle
  momentum, 3-bar momentum, 50% candle retracement, NR7, previous-day high/low sweeps
- Session / time rules: opening range breakout (5/15/30 min, first candle rule, Wieland), London breakout, Asian range
  breakout, NY open, gap fade, gap and go, overnight edge, Larry Williams volatility breakout (watch: Nasdaq only),
  Zarattini noise area (watch: Nasdaq only)
- Calendar: turn of month, end of month on stocks, sell in May, Santa rally, day of week, OPEX, FOMC, holidays,
  Russell rebalance (watch), seasonality on gold/oil
- Investing / rotation: 12-1 stock momentum, 52-week-high momentum, Livermore breakout, Darvas box, Rayner Teo
  Bollinger 200/4 on stocks, ETF momentum rotation, dual momentum / Faber / Fabian timing, sector rotation, TQQQ rules
  (DCA, 200-day, volatility switch = watch), leveraged ETF shorting, small-cap value funds, buy the dip vs DCA
- Crypto: dip buying, BTC/ETH ratio switch, SMA 2/116, ADX>50 trend (watch), VWAP+MACD momentum, power-law corridor
- Other: pairs trading, grid trading, martingale, gold triple-swap capture, news trading (1-second latency trick is
  FORBIDDEN by XM clause 67.3; jobs/CPI/Fed moves tested), scalping on 1-5 min (spread eats it), data-mined EAs
  (StrategyQuant genetic builds), "90% win rate" small-target rules

- Hunt batches 18-28 (round 4 pool): opening-range fade + Williams VIX Fix, Gann Square of 9, gold with a Treasury filter,
  crypto 4-week momentum, gold NY-open fade, yen SMA60 slope turn, trendline breaks through swing points, Coppock Curve,
  ZigZag channel (slope and inside-out), 14-bar extreme fade, Minervini trend template + VCP, oil weekday rule, Gold Concord
  multi-currency breakout, 15-minute candle fade, prior-day range breakout, Market Facilitation Index dip, breadth-scaled
  inverse-volatility (Keller style), moon phases, The Strat (inside bar + timeframe continuity), Bitcoin halving cycle (watch),
  regression slope + centre of gravity crypto trend (watch), VIX spike / VIX Bollinger S&P entries (= dip-buyer family)
- Hunt batch 29 (round 5): Elder Triple Screen / Force Index pullback, COT managed-money change trend-follow, COT
  speculator crowding fade (Shapiro), COT commercials-minus-managed-money z-score
- Hunt batch 30 (round 6): Gotobi days USDJPY, presidential election cycle (watch)
- Hunt batch 31 (round 7): January barometer, first-half (Jan-Jun) return filter, last-half-hour intraday momentum
- Hunt batches 32-33 (rounds 8-9): close-rank dip then 10-day closing-high breakout; fade yesterday's daily candle at the open
- Channel studies (2026-11-28): More Crypto Online Elliott one-two setup; The Trading Channel pullback + candle and
  break-and-retest with 1 ATR stop / 1.4R; ATR-sized false-breakout fade; harmonic patterns (Gartley, Cypher: pre-cost edge
  on 15m/1h, spread eats it)
- Rule library re-checks (2026-11-28): quarterly walk-forward picking of 102 standard rules; FX crosses (21) with the same
  library on 2011-2026 hourly data; gold trend with a 250-day bull-market switch
- Lead-lag (2026-11-29): one market's daily move predicting another's next 1-5 days (22 markets, follow / fade)
- Session EMA system (2026-11-29): EMA cross + 1h trend + session window + ADX + daily quota, and a 7-signal
  confluence vote with the same session / quota rules (1,400 setups, 0 pass)
- Volatility-breakout filters (2026-11-29): Crabel NR4 / NR20 / inside day, trend 50/200, hot / calm ATR regime,
  yesterday's direction (0 pass on both indices; hot market = watch)
- Gold by session (2026-11-29): long Asia / London hours, short New York hours (gold overnight drift), 0 of 10

- Breakout trade management (2026-11-29): profit targets, breakeven, trailing stops, time exits, VWAP exit, half stop, overnight holding of winners, pyramiding (adding to winners) - all fail on the US100/US500 breakout

- Market Profile open types (2026-11-29): open-drive follow, gap rejection fade to the gap fill, quiet-open opening-range breakout, adaptive combined; breakout at the Europe / Asia opens on US indices - all fail

- Batch 34 (2026-11-29): WaveTrend (LazyBear / Market Cipher) oversold cross, RSI(2) vs ADX(2) daily crypto, Schaff Trend Cycle + EMA200 scalp

- Intraday round 5 (2026-11-30): limit-order (passive) VWAP-band fades, round numbers on FX / indices / BTC (Osler reject and break), same-half-hour periodicity (Heston-Korajczyk-Sadka) - 0 of 276
- Intraday round 6 (2026-11-30): ML meta-labeling of the volatility breakout, overnight (Globex) range breakout and fade, intraday index pairs / relative value - 0 pass
- Round 7 (2026-11-30): Bitcoin / ETH CME gap fill, weekly opening-range breakout (Monday range) - 0 pass
- Round 8 (2026-11-30): weekend-gap continuation (crypto), variance-ratio trend/mean-reversion regime switch, market intraday momentum at gold / FX / crypto settlement times - 0 pass
- Round 9 (2026-11-30): multi-lookback trend ensemble (1h/4h Keltner), gold/silver ratio mean reversion, walk-forward ML on 4-hour bars - 0 pass
- Round 10 (2026-11-30): portfolio risk overlays on the gold / crypto trend bots (vol targeting, equity-curve trading, inverse-vol weights, drawdown brake) - 0 pass
- Round 11 (2026-11-30): crypto Keltner trade management (pullback entry, spread timing, chandelier / faster / slower exits) - 0 pass
- Round 12 (2026-11-30): crypto funding-rate crowding (contrarian), DVOL fear spike, volatility risk premium - 0 pass; funding / DVOL entry filters on the crypto Keltner bots - 2 pass the gates (small effect, see WHAT_WORKS)
- Round 13 (2026-11-30): exam-only retest of the 2 best DVOL longs - 0 pass
- Round 14 (2026-11-30): month-end London 4 pm fix equity-hedging flow (Melvin-Prins) on FX majors; crypto funding-settlement hour - 0 pass (crypto 1-hour trades die on XM's 0.27% spread)
- Round 15 (2026-11-30): FX cross-sectional (currency) momentum, monthly time-series momentum on 10 markets, gold around the London AM / PM auctions - 0 pass
- Round 16 (2026-11-30): home-currency time-of-day pattern (Ranaldo) on FX majors, gold-vs-EURUSD minute lead-lag scalp - 0 pass
- Round 17 (2026-11-30): synthetic dollar-index trend filter on the gold trend bot, weekend-gap fade on gold / FX majors - 0 pass
- Round 18 (2026-11-30): funding / DVOL exits on the crypto Keltner bots, gold trend bot exits (chandelier, wider target, break-even, time, EMA100) - 0 pass
- Round 19 (2026-11-30): S&P RSI(2) dip-buyer and Japan RSI(3) pullback replicated on gold, crypto and FX majors - 0 pass
- Round 20 (2026-11-30): pyramiding on the crypto Keltner bots - fails the pre-registered gate on Sharpe only (more money at equal drawdown)
- Round 21 (2026-11-30): crypto Keltner pyramiding follow-up exam 2025-26 - PASS (P1 / P2); gold trend pyramiding - fail
- Round 22 (2026-11-30): crypto Keltner breakdown shorts (with / without bear filters), gold 360-bar breakdown shorts - 0 pass
- Round 23 (2026-11-30): volatility-expansion long (gold, BTC / ETH), Friday weekend-squaring fade, London lunch reversal on FX majors + gold - 0 pass (crypto vol-expansion near miss)
- Round 24 (2026-11-30): US-dollar basket trend (7 majors as one trade), gold/silver ratio trend - 0 pass
- Round 25 (2026-11-30): crypto tick-volume ignition entries - 0 pass; FX carry ruled out by XM swap markup (1-3%/yr per side)
- Round 26 (2026-11-30): crypto second leg (enter only after a Keltner breakout is +2 ATR up) as a standalone bot - follow-up pass
- Round 27 (2026-11-30): engine audit - 2 swap bugs fixed, rounds 7-26 and gold/crypto scalping re-run at today's costs: no verdict flips to pass
- Round 28 (2026-12-01): high reward-to-risk exits (10R / 20R / 30R / 5R trailing) on squeeze boxes, trend pullbacks, tight-stop 20/55-day breakouts, ICT stop-hunt reversals (FX, gold, crypto) - 1 pass (crypto 20-day breakout 30R, very bumpy), 1 pass on paper only (crypto squeeze runner), rest fail
- Round 29 (2026-12-01): predicting big clean moves (target 10R / 20R / 30R before a 0.10 / 0.25-ATR stop) at every hour with a walk-forward tree model on 24 predictors (time, news, ranges, momentum, 20/55-day location, volume), FX / gold / crypto - 0 of 24 pass (model barely better than chance on unseen years; tiny stops lose to the spread)
- Round 30 (2026-12-01): direction of the next 0.5 / 1 / 2-ATR move by a walk-forward tree model with 'tired move' signals (swing leg, RSI, streaks, EMA distance), traded as a 1:1 bet, always-in stop-and-reverse, and confident-only with model exit (FX / gold / crypto) - 0 of 27 pass (coin toss on unseen years)
- Round 31 (2026-12-01): chart-shape matching (nearest past charts), neural net on raw hourly bars, whole-market model (10 markets + USD basket), their average - direction of the next 1-ATR move; timing model + 0.25-ATR straddle (FX / gold / crypto) - 1 of 39 passes on paper (gold neural 1:1 bet = gold rally, watch), rest fail
- Round 32 (2026-12-01): storm-score (predicted 1-ATR move within 8h) entry filters on Keltner 4h and Donchian 1h trend systems (10 markets) and the live gold / BTC / ETH bots - 0 of 6 pass (calm-hour entries worse = watch)
- Round 33 (2026-12-01): 20-hour z-score fade only in model-predicted calm hours (FX / gold / crypto) - 0 of 6 pass
- Round 34 (2026-12-01): calm-predicted exits (take profit / exit / break-even) on Keltner 4h and Donchian 1h trend trades, 10 markets - 0 of 6 pass
- Round 35 (2026-12-01): storm-hour breakout stop order on the trend side only (EMA50 / 20-day momentum), FX / gold / crypto - 0 of 12 pass
- Round 36 (2026-12-01): first touch of last week's / last month's high-low with a 0.25-ATR stop and 10-30R / runner targets, FX / gold / crypto - 0 of 24 pass
- Round 37 (2026-12-01): live-bot rules transferred (Keltner 4h on gold / FX, Donchian 360h on crypto / FX), long and short separately - 0 of 8 pass
- Round 38 (2026-12-01): ETH vs BTC beta-hedged spread snap-back (z-score 10/30 days) - 0 of 4 pass, loses strongly (divergences continue)
- Round 39 (2026-12-01): ETH vs BTC divergence-following (mirror of round 38 + fresh settings) - 0 of 8 pass (costs of two legs + swaps)
- Round 40 (2026-12-01): panic-hour bounce / spike fade (big hourly move on 3x tick volume), FX / gold / crypto - 0 of 12 pass
- Round 41 (2026-12-01): turn-of-the-month long on gold / BTC / ETH (3- and 5-day windows) - 0 of 4 pass
- Round 42 (2026-12-01): opening-range breakout at 00:00 UTC (60 / 120 min), FX / gold / crypto - 0 of 12 pass (crypto 2017-22 only)
- Round 43 (2026-12-01): Market Profile 80% rule (value-area re-entry), FX / gold / crypto - 0 of 6 pass
- Round 44 (2026-12-01): crypto breakout after the Friday options expiry (weekly / monthly) - 0 of 2 pass
- Round 45 (2026-12-01): daily 4 pm London fix pre-fix move fade, FX majors - 0 of 4 pass
- Round 46 (2026-12-01): crypto Keltner long on 2h / 6h / 8h / 12h / daily bars - 3 of 5 pass (2h, 6h, 8h) but correlated 0.84-0.97 with the live 4h bots (same edge)
- Round 47 (2026-12-01): gold Donchian long on 30m / 2h / 4h bars and 180 / 720-hour windows - 0 of 5 pass (gold drift; live rule beats random only 83%)
- Round 48 (2026-12-01): scale-out (half near target, half 30R / runner) on the crypto 20-day tight-stop breakout - 0 of 5 pass
- Round 49 (2026-12-01): other-coin trend confirmation filter on the crypto Keltner bots - fail
- Round 50 (2026-12-01): 200-day bear-market guard on the gold bot (2013-16 stress test) - fail
- Round 51 (2026-12-01): crypto second leg on 2h / 6h / 8h bars - 3 of 3 pass (2h strongest in 2025-26)
- Round 52 (2026-12-01): second leg (join a breakout at +2 ATR) on gold long / short, FX majors long / short, crypto shorts, 2h / 4h - 0 of 10 pass (crypto short 2h = watch)
- Round 53 (2026-12-01): crypto second leg on 1h / 30m bars, third leg (join at +4 ATR) on 2h / 4h - 4 of 4 pass (30m: $108 / $53 / $61 a month, day-trading hold)
- Round 54 (2026-12-01): nearby settings for the 2h crypto second leg - robust (9 of 9)
- Round 55 (2026-12-01): nearby settings for the 30m crypto second leg - robust (10 of 11; 15-minute bars fail on spread)
- Round 56 (2026-12-01): crypto second leg with Donchian / Bollinger / momentum bases, 30m / 2h - 6 of 6 pass, same trades as the Keltner second leg (corr 0.89-0.99)
- Round 57 (2026-12-01): second leg on 30m / 1h for gold longs and crypto shorts - 0 of 4 pass (gold 1h = watch, 2023-26 rally only)
- Round 58 (2026-12-01): 30-minute dip buys inside an open 4h crypto Keltner trade (hold / bounce / deep dip) - 1 of 3 on paper (DIP-HOLD, $4/mo in 2025-26, swap-sensitive = watch); bounce day trades fail
- Round 59 (2026-12-01): crypto catch-up trade (BTC second leg buys a lagging ETH and vice versa), 30m / 2h - 0 of 4 pass
- Round 60 (2026-12-01): storm-score filters on the 30m / 2h crypto second leg - 0 of 4 pass (30m STORM-ONLY near miss = watch)
- Round 61 (2026-12-01): 30m crypto second leg exits (2h / 4h trend exit, break-even stop) - 0 of 3 pass (plain exit stays)
- Round 62 (2026-12-01): practical profile of the 30m crypto second leg (lumpy: a few big trend months, several flat years)
- Round 63 (2026-12-01): low-spread / US-hours filters on the 30m crypto second leg - 0 of 2 pass (both near misses = watch)
- Round 64 (2026-12-01): crypto second leg ensemble over 30m / 1h / 2h / 4h at quarter risk - fail
- Round 65 (2026-12-01): 200-day bull / bear switch on the crypto second leg (long filter, bear-only shorts) - 0 of 4 pass
- Round 66 (2026-12-01): tight 0.75-ATR stop (5R target / run) on the crypto second leg, 30m / 2h - 0 of 4 pass (shaken out; huge swings)
- Round 67 (2026-12-01): gold round numbers ($25 / $50) fade first touch / follow hourly break - 0 of 4 pass (fading loses every year)
- Round 68 (2026-12-01): night scalper (evening 15-minute Bollinger fade) on the 7 FX majors - 0 of 2 pass (spread)
- Round 69 (2026-12-03): gold EMA 8/13/21 fan staircase (user's M1 chart): fan-open entry 1m / 5m / 15m, join at +2 ATR - 0 of 4 pass (negative before costs)
- Round 70 (2026-12-03): gold staircase step (pause to EMA13, buy-stop resumption) 1m / 5m / 15m - 0 of 3 pass (negative before costs)
- Round 71 (2026-12-03): tailored gold EMA fan, 144 versions (bar size, power candle, 4h / daily filters, exits, sides) chosen on 2017-22 - 0 qualify
- Round 72 (2026-12-03): gold EMA fan + power candle on 1h / 2h / 4h, 72 versions - 0 qualify
- Round 73 (2026-12-03): user's EMA fan on BTC / ETH, 48 versions - 3 qualified on 2017-22, all fail 2023-26
- Round 74 (2026-12-03): next wave after a pullback (swing waves, 3-bar turn entry, measured move / 2R / EMA21 ride), gold + crypto 15m-2h, 192 versions - 0 pass (crypto 2h = watch)
- Round 75 (2026-12-03): next wave after a pullback on 3h / 4h / 6h crypto, 48 versions - 1 passes the gates ($113 / $48 / $4 a month)
- Round 76 (2026-12-03): nearby settings for that pass - not robust (7 of 11; 2025-26 ~ flat) = watch
- Round 77 (2026-12-03): MAX TEST gold pullback / next wave, 46,080 versions (1m-4h, ribbon / 4h fan, sessions, 6 exits incl. staircase trail) - 0 pass; 1-min = coin flip before costs
- Round 78 (2026-12-03): gold ribbon-pullback long family (15 / 30-min, London-NY) as a whole - not real ($8 / -$1 / $7 a month) = watch
- Round 79 (2026-12-03): WHY gold's big moves don't pay (diagnostic) - big-move trades +$1,000/mo on 1-min, false starts -$1,400 to -$1,800/mo; entry comes after 52-65% of the move; no entry-time clue except a weak 30-min model -> round 80
- Round 80 (2026-12-03): gold 30-min pullback + entry-time model (A) PASS with caveats ($24 / $64 a month, best 3 trades = 67%, seen years) = demo candidate; wider-stop 2R ribbon pullback (B) FAILED
- Round 81 (2026-12-03): $-a-day scoreboard of all passed streams on $1,650 - $13-14 a trading day in 2023-26 (goal $30; needs ~$3,600 or ~6 more streams)
- Round 82 (2026-12-03): crypto second leg 15-min / SHORT 30-min / SHORT 1-hour, gold second leg 30-min, crypto pullback model 30-min - 0 of 5 pass
- Round 83 (2026-12-03): $1,000 / 10% risk engine (day stop, shrink, hot hand, open cap; 96 settings) on all passed streams - 0 lose small; 10% = $30/day but -$2,759 drop
- Round 84 (2026-12-03): fix the losing stretches - per-stream trend gate / dead weight out / both: 0 of 3 work (streams uncorrelated; small edges)
- Round 85 (2026-12-03): size by market-wide trendiness at entry - no pattern at entry (hindsight only) - FAILED
- Round 86 (2026-12-03): one pooled learning model (all 10 streams' trades) skips / halves expected losers - no skill on unseen years - FAILED
- Round 87 (2026-12-03): risk budgeting (edge / variance, mean-variance, equal swing, t-stat thirds weights per stream) - FAILED, equal sizes best
- Round 88 (2026-12-03): yen trend (USDJPY 1h Keltner 50 / 2.5 long) as an 11th stream - real alone (beats random 95%) but longer losing stretches - FAILED (watch)
- Round 89 (2026-12-03): shelved crypto second / third legs (2h / 1h / 4h, third 2h) added as streams - FAILED (third leg 2h alone = post-hoc watch)
- Round 90 (2026-12-04): gold playbook - 30-min pullback with the 4-hour trend, staircase stop, built as a bot - PASSES (backtest), ~$1-4 a day at $20 a trade
- Round 91 (2026-12-04): GFT prop challenges replayed on our bots - income system fits 2 Step GOAT $100K ($248, no consistency rule), ~$20-50 a trading day funded (backtest); gold bot alone a weak fit; 1%-floating account breaks on slippage
- Round 92 (2026-12-04): scalping RRR test (1:0.5 to 1:3, 1/5/15-minute, gold/FX/crypto, 4 entries + random) - 0 of 780 pass; RRR changes nothing, the spread share of the stop decides (FAILED)
- Round 93 (2026-12-04): AMD / ICT Power of 3 (Asian range sweep in London + close back inside, midnight-open fake + reclaim / limit; 4 exits; gold/FX/crypto) - 0 of 288 pass; after a sweep price extends 46% vs reverses 39% (FAILED)
- Round 94 (2026-12-05): gold AMD with 9 ICT confluences (SMT vs DXY, discount, PDH/PDL sweep, MSS, FVG, displacement, tight range, killzones, news), score + 46,860-mix search - 0 pass, best mix under the noise ceiling, leads fail on FX/crypto (FAILED)
- Round 95 (2026-12-06): user's gold 1-min chart - sell / buy the pullback retest of EMA 8/13/21 with EMA 200 trend, 1R / 2R / ride; replay on the user's 2 weeks (-$664, screenshot day +$264) and 2017-26 - 0 of 9 pass (coin flip before costs)
- Round 96 (2026-12-06): Bitcoin / ETH US-clock since the spot ETFs ("10 am dump", sell US hours, buy outside them) - 0 of 5 pass; post-16:00 bounce smaller than the spread (watch)
- Round 97 (2026-12-06): social media - Stacey Burke First Red / Green Day (3-day setup) and ADR exhaustion fade (TradingView ADR scripts) - 0 of 26 pass. Also seen and already covered: CRT 1/5/9, TTrades fractal, EBP engulfing, dealing range, ICT Venom / macros, IFVG, Daye quarterly theory (= AMD timing), Malaysian SnR (= S/R), QML, Gaussian channel (= crypto band breakout)
- Round 98 (2026-12-06): copy-trading records (MQL5 / Darwinex) - top-copied are mostly grid; new: central-bank decision drift (ECB / BoE / BoC / RBA / RBNZ / SNB, Thales style) - 0 of 18 pass (big first moves = watch)

## Not testable here (no data)
Options (0DTE, wheel, condors, covered calls), binary options, fundamentals screens (P/B, ROE, F-score, FCF yield,
earnings), Indian / other single-country stocks, small caps with volume, prediction markets, paid/private indicators
whose formula is not given.
