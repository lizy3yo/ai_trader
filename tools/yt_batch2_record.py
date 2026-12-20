"""Write hunt batch 2 verdicts: tracker documents (results/yt_hunt/seed_b2/<id>.json) + registry statuses.

  python tools/yt_batch2_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 2 verdicts (results/yt_hunt/batch2_results.txt)
 "9_BOIQjvhAM": ("Day trading", "77% win rate", "Fade the first 15-min candle at its far end, Fibonacci 38.2% target",
                 "Opening-range / first-candle family", "Duplicate", "duplicate", {},
                 "Same family as tested opening-range rules; the channel's own 5-year test lost (profit factor 0.92, 37% wins)"),
 "O5E3d3iAWQo": ("Swing", "Wyckoff spring tested 5 years", "20-day support sweep + close back on volume, 1:2",
                 "Liquidity sweep / Wyckoff-SMC family", "Duplicate", "duplicate", {},
                 "Tested family (sweeps lose after costs); the channel's own figures lose (-0.28% per trade) and do not add up"),
 "_V6L81731hI": ("Day trading", "90%+ win rate, backtested 10,000 times", "Discretionary first-bar retrace / second breakout / colour change at levels",
                 None, "Not testable", "not_testable", {}, "Discretionary entries; no backtest is shown despite the title"),
 "fQoxfGzRsSA": ("Scalping", "92% win rate", "Parabolic SAR flips below price above EMA200, fixed % stop/target",
                 "Parabolic SAR + EMA200 with fixed % exits", "Fail", "tested", {"win": 90, "trades": 732},
                 "13%/1% wins 85-90% but loses on Bitcoin (-0.25 to -0.37% per trade); 9%/10% +0.47% on BTC 1-hour but +0.11R (t 1.5) elsewhere"),
 "gH4QPEGD_0g": ("Trend", "16% a year since 1993", "Buy a 250-day closing high, sell on RSI(2) > 99 or after 75 days",
                 "52-week-high momentum + RSI(2) exit", "Fail", "tested", {"win": 66, "trades": 1454, "mkts": "38/54"},
                 "54 stocks +1.5% per trade but random entries with the same holds made +2.3%; SPY 4.6%/yr vs 10.6% holding"),
 "a-D-qbFkOeQ": ("Investing", "Up to 13%/yr, small drawdowns", "Turn of the month; Fabian 3-index 39-week timing; Meb Faber SPY/TLT/GLD momentum",
                 "Calendar and trend-timing models (turn of month, Fabian, Faber)", "Fail", "tested", {},
                 "Turn of month 6.0%/yr vs 10.6%; Fabian 4.7% vs 8.4%; Faber 9.1% vs 10.8% with a far smaller worst drop (-20% vs -51%)"),
 "wSF9XsznGak": ("Day trading", "+$37,000, 57.5% wins on NAS100", "Oliver Velez 20 MA pullback: red-candle high break, 1:1, NY hours",
                 "20 MA pullback (Oliver Velez)", "Fail", "tested", {"avgR": -0.32, "t": -7.7, "win": 34, "mkts": "0/11", "trades": 483},
                 "Loses on all 11 markets; Nasdaq -0.15 to -0.34R per trade even when the entry candle is not allowed to stop out"),
 "w6BHGST4bAk": ("Day trading", "70% win rate at 1:1", "Daily + 4h bias, two-red-candle level break, buy stop on the pullback",
                 "NY-open breakout / candlestick family", "Duplicate", "duplicate", {},
                 "Tested families; the channel's own test found only 16 trades and most markets lost after the spread"),
 "FYCmh00SHGA": ("Investing", "11-13%/yr long-term portfolios", "60/40, 75/25, 90/10, All-Weather, Permanent, Golden Butterfly, yearly rebalance",
                 "Static allocation portfolios", "Pass", "tested", {},
                 "2007-2026: 90/10 stocks/short bonds 9.5%/yr vs SPY 10.2% with a smaller drop (passes, = index investing); Permanent 6.6%/yr with only -18% worst drop; 60/40 7.9%"),
 "F8iJURzgOKg": ("Day trading", "Prop firm strategy", "Asian session range breakout, stop other side, 1:1 and 1:3",
                 "Session range breakout (Asia)", "Fail", "tested", {"avgR": -0.093, "t": -14.9, "win": 45, "mkts": "1/8", "trades": 19350},
                 "Loses on 7 FX majors + gold (1:1 -0.09R, 1:3 -0.09R)"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b2"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 2",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 2", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
