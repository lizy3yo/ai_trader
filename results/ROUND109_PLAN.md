# Round 109 plan (written 2026-12-20, before any result on these markets): chart patterns with the trend, crypto + FX

User: "better if what we do is buy when it is rising and sell if it is falling" + "what about the pattern recognition".
Round 108 tested 9 patterns on GOLD only (0 of 216 pass; watch: inverse head and shoulders buys). Here the SAME code and
settings (`tools/round108.py`, nothing re-tuned) run on markets they have never seen: CRYPTO (BTC, ETH) and FX (7 majors).
- Patterns DT TT HS RECT DTRI STRI WEDGE FLAG SFP; 15m / 1h / 4h; buys and sells apart.
- W0 no filter; W1 only with the trend (buy above the daily EMA20, sell below it) = the user's rule.
- Exits by invalidation only: I1 the pattern's last swing, I2 back through the broken line; both trail with new swings.
Tries: 9 x 3 x 2 x 2 x 2 = 216 per group, 432 in all (about 10 reach BUILD t >= 2 by luck if costs were zero).
Main question fixed in advance: do inverse head and shoulders BUYS (round 108's watch item) also pay on crypto and FX?

Gate as round 108: BUILD 2017-22 n >= 100, avg > 0, t >= 2; CHECK 2023-24 > 0; EXAM 2025-26 > 0; > 0 at 1.5 x spread in all
three; beats random entries (same side, stop size, exit rule, +-60 days) >= 90% in BUILD and in CHECK+EXAM; a crypto pass must
also add money to the Keltner bots. $ = $10 risk a trade. Tool `tools/round109.py` -> `results/round109/results.txt`.
Live bots are NOT touched.

## Follow-up plan (written after the main run, before this check): is the one pass a lucky setting?
CRYPTO 1h FLAG BUY W1 I1 is the only gate + random pass. Change one setting at a time: pole 3 / 3.5 / 4.5 / 5 ATR (base 4), pullback
20-50% / 10-60% / 20-70% (base 20-60%), pole length 10 / 20 bars (base 15), bars 30m / 2h (base 1h), and each coin alone.
Robust = at least 8 of the 11 neighbours positive in all three periods, and both coins positive in all three.
Tool `tools/round109b.py` -> `results/round109/robust.txt`.

## Result (2026-12-20, `results/round109/results.txt`, `robust.txt`): no new bot; 1 of 432 to the watch list
- **The user's rule helps but is not enough.** All patterns pooled, buys with the trend vs any time (B / C / E, $10 risk): gold
  -$0.28 / +$0.89 / +$2.67 vs -$0.86 / +$0.33 / +$1.24; crypto +$1.03 / -$0.37 / -$0.71 vs -$0.08 / -$0.70 / -$1.53. Sells in a
  falling market still lose in 2017-24 (gold -$1.23 / -$2.65 / +$0.52; crypto -$0.39 / -$2.51 / -$0.95). FX loses ~$2 a trade.
- **Inverse head and shoulders buys (round 108's watch item) do NOT carry over:** with the trend, crypto +$0.77 / -$1.55 / -$0.12,
  FX -$1.95 / -$1.65 / -$1.48. Gold's result was mostly gold's rally.
- **One pass of gate + random: crypto 1h bull flag, buy in an uptrend, exit when invalidated.** +$4.70 / +$1.43 / +$6.85 a trade
  (t 2.4 / 0.5 / 1.2), win 31-38%, about 24 trades a year, beats random 94% / 100%. But:
  - it does not add money to Keltner in all three periods ($10.6 / $14.0 / $11.0 vs $14.0 / $17.8 / $4.4 a week at $33; better only
    in 2025-26);
  - robust check fails: 9 of 11 neighbours hold, but ETH alone loses in 2023-24 (-$1.48) and 30m bars lose in all three;
  - 70% of the profit comes from the 5 best trades; 1 pass in 432 tries is about what luck can give.
Status: WATCH (crypto 1h bull flag), everything else FAILED. Live bots untouched.
