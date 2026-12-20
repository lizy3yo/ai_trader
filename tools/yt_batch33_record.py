"""Write hunt batch 33 verdicts: tracker documents (results/yt_hunt/seed_b33/<id>.json) + registry statuses.

  python tools/yt_batch33_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 33 verdicts (results/yt_hunt/batch33_results.txt)
 "0X2f9BpZft4": ("Day trading", "1,261 trades, +97.8R, 43% win since 2022; 2026 negative, failed its own robustness test", "Nasdaq: at the open trade against the previous daily candle; stop 0.5 x previous range, target 3R, flat the same day",
                 "Fade the previous daily candle at the open", "Fail", "tested", {"avgR": 0.056, "t": 2.3, "win": 43, "mkts": "2/5", "trades": 2463},
                 "US100 2017-2026 (XM 1-min, spreads): +0.056R per trade, per-day t 2.3, 9/10 years up, but the gain is the long side (buy after a down day = S&P dip-buy family); US500 t 1.1, US30 / GER40 / gold flat or negative"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b33"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 33",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 33", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
