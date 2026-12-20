"""Write hunt batch 23 verdicts: tracker documents (results/yt_hunt/seed_b23/<id>.json) + registry statuses.

  python tools/yt_batch23_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 23 verdicts (results/yt_hunt/batch23_results.txt)
 "CdkCkHJ_Qfo": ("Day trading", "100 manual trades on gold: ~41% win, +22% at 0.5% risk", "Buy stop at yesterday's high / sell stop at its low; stop 10% of the range back inside, target 25% of the range beyond (2.5R); cancel at noon if untriggered",
                 "Prior-day range breakout (Rampton FX)", "Fail", "tested", {"avgR": -0.575, "t": -14.9, "win": 13, "mkts": "0/1", "trades": 847},
                 "GOLD M15 2022-26: 13% win, -0.58R per trade; H1 2010-26 3% win; 11 markets lose. The stop (10% of the range) sits inside normal noise"),
 "ngV0dGe3eqM": ("Swing", "358 trades, 4.7%/yr, invested 25%, max drawdown under 10%", "Buy SPY when the Market Facilitation Index ((high-low)/volume) rises on falling volume and is below its 21-day average; exit not stated (QS exit used: close above yesterday's high)",
                 "S&P 500 short-term dip-buy (same family as the proven S&P dip-buyer)", "Fail", "tested", {"t": 3.9, "win": 71, "trades": 604},
                 "SPY 1993-2026: +0.24% per trade, t 3.9, but random entry days with the same exit average +0.17% and the rule beats only 86% of them: the exit makes the profit; QQQ t 1.3, 5-day exit t 1.5"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b23"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 23",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 23", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
