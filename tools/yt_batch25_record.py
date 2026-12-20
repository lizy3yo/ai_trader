"""Write hunt batch 25 verdicts: tracker documents (results/yt_hunt/seed_b25/<id>.json) + registry statuses.

  python tools/yt_batch25_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 25 verdicts (results/yt_hunt/batch25_results.txt)
 "y9VVoOaJy0s": ("Investing", "1990-2026 9.5%/yr vs S&P 10.6%, worst drop -11.5% vs -55%, Sharpe 0.95", "Monthly: offensive ETFs above their 12-month average weighted by 1/volatility; offensive share = breadth (fraction positive), rest in bonds",
                 "Breadth-scaled inverse-volatility allocation (Keller style)", "Fail", "tested", {},
                 "ETFs 2007-2026: 6.5%/yr, -19% worst drop, Sharpe 0.73 vs SPY 11.2%, -51%, 0.76 and 60/40 8.4%, -30%, 0.89; 0 of 6 robustness checks pass. Safer, but gives up too much return"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b25"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 25",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 25", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
