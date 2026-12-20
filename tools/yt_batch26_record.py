"""Write hunt batch 26 verdicts: tracker documents (results/yt_hunt/seed_b26/<id>.json) + registry statuses.

  python tools/yt_batch26_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 26 verdicts (results/yt_hunt/batch26_results.txt)
 "XlRJguaGKd0": ("Investing", "Moon-phase timing; the video's own test loses to buy-and-hold on SPY, Tesla and Apple", "Hold the stock from full moon to new moon, cash otherwise",
                 "Calendar / seasonal family", "Fail", "tested", {"t": 1.1},
                 "SPY 1993-2026: 6.2%/yr vs 10.6% holding (Sharpe 0.62 vs 0.76); full-to-new days +0.061% vs +0.032%, difference t 1.1, beats 87% of random calendars: no real effect"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b26"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 26",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 26", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
