# Hunt batch 32 plan (2026-11-27), written before testing - search round 8 (92 terms, registry 52,976; 150 promising
titles, 147 transcribed and screened in s067-s071): 1 new rule.

## yVxQW16BotI - close-rank dip then new 10-day closing high (S&P 500 daily, software demo, no results shown)
Signal: a close in the lower half of the previous 10-day range (close < low10 + 0.5 x (high10 - low10), using the 10 days
before), followed within 5 trading days by a close above the previous 10-day high -> buy at the next open. Long only.
Exits tested apart: A the video's take-profit +50% / stop -20%; B out after 10 trading days; C stop 2 x ATR(14),
target 3 x ATR. SPY 1993-2026 (0.05% per side) vs 300 random entry sets with the same exit and count (pass: t >= 3 and
above the 95th percentile); 11 markets D1 with XM costs (B1.summarize, exit C, R = 2 ATR).
