"""Write hunt batch 21 verdicts: tracker documents (results/yt_hunt/seed_b21/<id>.json) + registry statuses.

  python tools/yt_batch21_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 21 verdicts (results/yt_hunt/batch21_results.txt + batch21_robust.txt)
 "Sr9gkLKhORc": ("Day trading", "EURUSD 15m 10 years: 750 trades, 55% win, PF 1.59, max drawdown 16.6%", "A bar opens below the 14-bar low (above the 14-bar high) -> fade it at that open; stop 79 pips, target 56 pips; break-even after 3 ATR(60); flat by the session end",
                 "14-bar extreme fade at the open", "Fail", "tested", {"avgR": -0.053, "t": -2.2, "win": 24, "mkts": "0/1", "trades": 188},
                 "EURUSD M15 2022-26 -0.05R (t -2.2), H1 2010-26 -0.06R; 11 markets M15 -0.05R, 1/11 positive"),
 "WJS0YjrdJac": ("Swing", "Fair audit: +0.48R on 29 trades after survivorship correction (+0.29R without 2024)", "Minervini trend template (price > SMA50 > 150 > 200, near 52-week high, top-30% momentum) + volatility contraction -> buy the breakout; stop at the base low (max 8%), 3R or SMA50 exit",
                 "Minervini trend template + contraction breakout", "Fail", "tested", {"avgR": 0.127, "t": 1.8, "win": 34, "trades": 14564},
                 "S&P 500 stocks 1996-2026: +0.13R per trade vs +0.07R for random entries with the same exits, but grouped by month only t 1.8 and as a 10-stock portfolio 4.5%/yr vs 18.1% holding the same stocks. Survivor-only data"),
 "uZnmmJVqe9Q": ("Swing", "WTI: Thursday-Friday long + Friday-Monday short +$146k per contract since 2001; video's own data shows the short half fading", "Long oil from Thursday's close to Friday's close; short from Friday's close to Monday's close",
                 "Calendar / seasonal family", "Fail", "tested", {"t": 0.7, "trades": 1510},
                 "OILCash D1 2010-26 with XM costs: +0.04% per trade, t 0.7; long leg t 0.4, short leg t 0.6 and gone since 2019"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b21"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 21",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 21", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
