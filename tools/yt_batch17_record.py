"""Write hunt batch 17 verdicts: tracker documents (results/yt_hunt/seed_b17/<id>.json) + registry statuses.

  python tools/yt_batch17_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 17 verdicts (results/yt_hunt/batch17_results.txt)
 "3M6yT6Byad0": ("Day trading", "Own test: 1,912 trades, pivots work as a map but trading them is ~break-even",
                 "Floor pivots from yesterday: fade the first touch of S1/R1 back to P, or buy the first close above R1 for R2; stop 0.5 ATR beyond",
                 "Pivot points (fade + breakout)", "Fail", "tested", {"avgR": -0.24, "t": -24.9, "win": 31, "mkts": "0/11", "trades": 17174},
                 "All 4 versions lose on all 11 markets after XM costs: H1 fade -0.24R, H1 breakout -0.25R, M15 -0.31 to -0.34R; worse than random entries"),
 "KJFzzS0pvhA": ("Swing", "Own test: 94,408 trades, every KAMA entry loses after spread", "KAMA(10,2,30): trade the slope turn after a flat stretch (or the first pullback to the rising line), exit on a close back through KAMA",
                 "KAMA slope turn / pullback", "Fail", "tested", {"avgR": -0.034, "t": -2.1, "win": 34, "mkts": "2/11", "trades": 4748},
                 "Best version (H4, efficiency ratio > 0.6) -0.03R; H1 -0.11R; the pullback entry the video favours is the worst (-0.25 to -0.36R). Agrees with the video's own test"),
 "NMSnIl8qqMU": ("Swing", "41%/yr 2022-26, 195 trades, 60% win, max drop 16%", "Weekly Darvas box: 6+ week sideways box (range >= 20%), breakout close 4% above, top-quarter close, above EMA20, MACD > 0; stop at 33% of the box; partial exits at 2R/3R/4R, stop raised each R",
                 "Darvas box breakout (stocks, weekly)", "Fail", "tested", {"avgR": 0.582, "t": 17.0, "win": 50, "trades": 2810},
                 "Today's 503 S&P 500 stocks 1996-2026: +0.58R per trade, but random buys with the same exits earn MORE (+0.78R) -> no entry edge; 2022-26 window +0.61R vs random +0.49R. Survivor-only universe; his quality/growth/volume filters not available"),
 "b5IX_PbEkcM": ("Investing", "Own test: Livermore's rule beat buy-and-hold in 0 of 13 markets, but cut every crash to ~11%", "Buy at a new 52-week high (pyramid 1/3 steps), sell 10% below the highest close",
                 "52-week-high breakout (Livermore)", "Duplicate", "duplicate", {},
                 "Same family as the batch-2 52-week-high fail. Engine check reproduces the video: SPY 7.5%/yr vs 10.5% hold, -22% vs -55% worst drop, 15 trades (video 6.3%, -21%, 15); loses to holding on QQQ, IWM, GLD, TLT too"),
 "WUdl75rw4Jo": ("Swing", "BTC 4h: +279%, 153 trades, 60% win (TradingView)", "Above EMA200, price re-enters the dynamic linear-regression channel from below -> long (mirror short); exit at the middle line or an EMA200 cross",
                 "Band mean reversion with trend filter", "Duplicate", "duplicate", {}, "Band re-entry with a trend filter: same family as Bollinger/Keltner mean reversion with a trend filter (failed earlier)"),
 "3iPZbudKK9Y": ("Day trading", "Genetic-algorithm build on EURUSD 2013-2022: PF 1.53, in- and out-of-sample alike", "QQE cross + Connors RSI(3,28,96) < 70 -> buy stop at EMA20 of the typical price (3 bars), 2 ATR stop, exit Friday close",
                 "QQE + Connors RSI (data-mined)", "Fail", "tested", {"avgR": 0.034, "t": 0.5, "win": 27, "mkts": "1/1", "trades": 822},
                 "EURUSD H1 2013-22 (the video's data) +0.03R, t 0.5 with a losing second half; 11 markets H1 -0.09R. A data-mined rule that does not hold up"),
 "h5Arf5VcVdc": ("Day trading", "Own test 2021-26: +17.6R Nasdaq, +26.9R S&P, +85.7R Dow, but 5 best days carry it", "First close outside the 9:30-9:45 NY range sets the side; enter, stop at the other end of the candle, trail behind each new swing, out by 15:55",
                 "Opening-range breakout, swing trail (Wieland)", "Fail", "tested", {"avgR": 0.044, "t": 1.2, "win": 36, "mkts": "2/2", "trades": 2099},
                 "US100 + US500 M15 2022-26 +0.04R, t 1.2 (box stop t 1.7) - far from the bar; M5 2025-26 -0.02R and only the 5 best days were profitable. Same picture as the video: a few big days, no reliable edge"),
 "3dAs980enns": ("Scalping", "Own MT5 test on EURUSD: -25% of the account", "Grid every 100 points: at each level open a buy and a sell and close the oldest winning position; no stop",
                 "Grid trading", "Fail", "tested", {"trades": 16},
                 "Restarted each January with XM costs and swaps: 0 of 16 years positive on EURUSD (avg -$48,000 per 0.01 lot after closing all, up to 16,000 open positions), 0/16 USDJPY, 0/6 gold. Closed trades look profitable while the open losers pile up"),
 "4IYOCz4vsHk": ("Investing", "Quality small-cap value 30 stocks: 18.1%/yr vs SPY 7.85% (2000-2025)", "30 cheapest small caps by price/book with ROE > 5% and debt/equity < 2.5, equal weight, rebalanced each July",
                 "Small-cap value", "Fail", "tested", {},
                 "Their stock screen needs fundamentals history (not testable here). The small-cap value funds IJS/IWN/VBR: 9.1-9.6%/yr vs SPY 8.2-10.4% but deeper drops (-60% vs -55%) and lower Sharpe -> fail the investing bar"),
 "fQkY-YM_1yM": ("Day trading", "Own 24 tests on Nasdaq + gold: best 4h Nasdaq +0.19R before costs; rejected by their shuffled-price test", "Candle Range Theory: candle 2 sweeps one side of candle 1 and closes back inside -> trade to the other side, stop beyond the sweep",
                 "Liquidity sweep / Wyckoff-SMC family", "Duplicate", "duplicate", {}, "Turtle Soup / liquidity-sweep family (failed batch 5); the video's own shuffle test rejects it too"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b17"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 17",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 17", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
