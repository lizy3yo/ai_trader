"""Write hunt batch 27 verdicts: tracker documents (results/yt_hunt/seed_b27/<id>.json) + registry statuses.

  python tools/yt_batch27_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 27 verdicts (results/yt_hunt/batch27_results.txt + batch27_robust.txt)
 "SoqRHI5ldXs": ("Swing", "+0.45-0.55% per trade, 4.6-4.8%/yr, invested 12-13% of the time", "Buy the S&P 500 when VIX spikes (above its 10-day upper Bollinger band, or a new 20-day high with RSI(5) > 65); sell on a close above yesterday's high",
                 "S&P 500 short-term dip-buy (same family as the proven S&P dip-buyer)", "Duplicate", "tested", {"t": 4.2, "win": 74, "trades": 335},
                 "Works: SPY 1993-2026 +0.47% per trade, t 4.2, beats 100% of random entries with the same exit. But 78% of its signal days are within a day of an RSI(2) dip signal: the proven S&P dip-buyer again"),
 "xxXqTzVu7bw": ("Trend", "1,000+ trades, +4% per trade, 2,629% total, 43% win, max drawdown 24%", "Daily: close above EMA50, 21-bar linear-regression slope > 0 and centre-of-gravity oscillator rising -> long; exit when the slope crosses below its signal (mirror short)",
                 "Regression slope + centre of gravity trend (crypto)", "Watch", "tested", {"avgR": 0.499, "t": 3.3, "win": 50, "mkts": "2/2", "trades": 296},
                 "BTC + ETH D1: +0.50R per trade (R = 2 ATR), t 3.3, correlation with the Keltner pass only +0.54; every variant is positive but only 5 of 13 reach t 3; second half +0.18R, 2021-26 t 1.7; 11 markets flat"),
 "RNP18fVDZ54": ("Day trading", "No results (concept lecture)", "The Strat: trade inside-bar breaks only when price is above (below) the hour, day, week and month opens; stop at the other side of the bar, target the prior range extreme",
                 "Candlestick-pattern family", "Fail", "tested", {"avgR": -0.29, "t": -6.9, "win": 21, "mkts": "0/2", "trades": 1647},
                 "US500 + US100 H1: 21% win, -0.29R per trade; 11 markets H1 -0.38R, 0/11"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b27"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 27",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 27", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
