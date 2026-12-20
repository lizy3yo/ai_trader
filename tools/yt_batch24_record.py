"""Write hunt batch 24 verdicts: tracker documents (results/yt_hunt/seed_b24/<id>.json) + registry statuses.

  python tools/yt_batch24_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 24 verdicts (results/yt_hunt/batch24_results.txt)
 "reA1mxHkEFA": ("Investing", "Buy 6 months before each Bitcoin halving, sell 18 months after; the video itself says only 3 cycles", "Hold BTC from 6 months before to 18 months after each halving (2016, 2020, 2024); cash otherwise",
                 "Bitcoin halving cycle", "Watch", "tested", {},
                 "BTC 2016-26: 87.9%/yr, -56% worst drop, Sharpe 1.37 vs holding 60.9%, -83%, 1.00 (passes on paper); from 2013 it trails holding (63.8% vs 86.8%). Only 3 cycles with windows picked afterwards: cannot be tested statistically"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b24"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 24",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 24", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
