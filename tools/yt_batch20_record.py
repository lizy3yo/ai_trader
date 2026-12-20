"""Write hunt batch 20 verdicts: tracker documents (results/yt_hunt/seed_b20/<id>.json) + registry statuses.

  python tools/yt_batch20_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 20 verdicts (results/yt_hunt/batch20_results.txt)
 "qsGods8F-9c": ("Investing", "Coppock: 6.1%/yr since 1960 vs 7% buy-and-hold, max drawdown 30% vs 52%", "Hold the S&P 500 while the monthly Coppock Curve (WMA10 of ROC14 + ROC11) is above its 10-month average, else cash (the video's Fabian and 200-day rules were tested before)",
                 "Coppock Curve timing", "Fail", "tested", {},
                 "SPY 1993-2026: 5.2%/yr, -34% worst drop, Sharpe 0.59 vs holding 10.5%, -55%, 0.76; 2007-26 7.0% vs 10.2% (Sharpe 0.72 both). Safer but gives up too much return"),
 "nOnMtJr87WY": ("Swing", "12-year test on 18 FX pairs: +$111k, profit/drawdown 6.68 with the chase filter (ZigZag step not disclosed)", "Channel through the last 8 ZigZag peaks and troughs; when it flips direction, enter that way and hold until the opposite flip; skip if price already ran half a step in 72 hours",
                 "ZigZag channel trend", "Fail", "tested", {"avgR": -0.539, "t": -1.1, "win": 32, "mkts": "2/7", "trades": 416},
                 "7 FX majors H1 (our 1% / 0.5% ZigZag steps): -0.5 to -3.3R per trade (R = 2 ATR), worse than random entries; 11 markets also lose. Step not disclosed, so approximate"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b20"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 20",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 20", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
