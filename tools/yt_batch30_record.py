"""Write hunt batch 30 verdicts: tracker documents (results/yt_hunt/seed_b30/<id>.json) + registry statuses.

  python tools/yt_batch30_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 30 verdicts (results/yt_hunt/batch30_results.txt)
 "2JrqplU9wLc": ("Investing", "9 trades in 10 years, +8.3% total, 0.8%/yr vs +315% buy and hold (SPY)", "Presidential cycle: hold the S&P 500 from October of the midterm year to the end of the pre-election year, cash (T-bills) otherwise",
                 "Presidential election cycle", "Watch", "tested", {"t": 2.5},
                 "S&P 500 1928-2026: window months +1.22% vs +0.40% (t 2.5, misses t 3), best of all 48 possible windows, Sharpe 0.35 vs 0.26, worst drop -63% vs -86%. But SPY 1993-2026 t 1.8, gap gone since ~2010, 6.8%/yr vs 10.6% holding"),
 "TxNrfJ_E_mY": ("Day trading", "50.4% win, -$159 on 125 trades (2 years hourly); daily test p 0.64", "Gotobi days (5th, 10th, ... 30th, shifted to the prior business day): buy USDJPY at 03:00 Tokyo, sell at the 9:55 fix",
                 "Gotobi day USDJPY Tokyo-fix drift", "Fail", "tested", {"t": 1.8, "win": 54, "trades": 971},
                 "USDJPY H1 2010-2026: +1.4 bp per morning after spread (t 1.8), beats ordinary mornings (t 3.5), but faded: 2010-17 +4.5 bp, 2018-21 +1.3, 2022-26 -3.3 bp. Post-fix fade: nothing"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b30"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 30",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 30", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
