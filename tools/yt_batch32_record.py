"""Write hunt batch 32 verdicts: tracker documents (results/yt_hunt/seed_b32/<id>.json) + registry statuses.

  python tools/yt_batch32_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 32 verdicts (results/yt_hunt/batch32_results.txt)
 "yVxQW16BotI": ("Swing", "None shown (software demo)", "S&P 500 daily: a close in the lower half of the previous 10-day range, then within 5 days a close above the previous 10-day high -> buy; exits +50% / -20%",
                 "Close-rank dip then new 10-day closing high", "Fail", "tested", {"t": 0.8, "win": 62, "trades": 254},
                 "SPY 1993-2026: 10-day hold +0.14% per trade (t 0.8), 2 ATR stop / 3 ATR target t 0.4, video exits 18 trades t 2.5; worse than random entries (18-20%). 11 markets D1 -0.00R"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b32"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 32",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 32", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
