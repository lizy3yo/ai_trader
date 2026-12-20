"""Write hunt batch 31 verdicts: tracker documents (results/yt_hunt/seed_b31/<id>.json) + registry statuses.

  python tools/yt_batch31_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 31 verdicts (results/yt_hunt/batch31_results.txt)
 "Y8pFmOMluTs": ("Investing", "After an up January the rest of the year averaged +12%; rule gives only a slight pre-tax gain", "January barometer: after a down January hold T-bills until the next year, otherwise stay in the S&P 500",
                 "January barometer", "Fail", "tested", {"t": 1.6},
                 "S&P 500 1928-2026: Feb-Dec +8.9% after up Januaries vs +3.1% after down ones, t 1.6; strategy Sharpe 0.32 vs 0.26 but SPY 1993-2026 t 0.6 and 8.4%/yr vs 10.6% holding"),
 "_rXJFL5S20Y": ("Investing", "Average trade about +5.5% after a positive first half vs +2.8% after a negative one (Dow since 1920)", "Buy the Dow at the first July bar only if January-June was positive; sell at the first bar of the next year",
                 "First-half return filter (July-December)", "Fail", "tested", {"t": 1.3, "trades": 64},
                 "S&P 500 1928-2026: Jul-Dec +5.8% after a positive first half vs +1.3% after a negative one, t 1.3; no better than holding every Jul-Dec (t 0.7). Dow 1992-2026 t 1.2, SPY t 1.5"),
 "y9vzAlgmFvA": ("Day trading", "Flat to negative: about +0.017R in the study period, -0.065R in the control", "At 15:29 ET, if the move since yesterday's close is at least 0.25 x average daily range, follow it at 15:30; stop 0.25 ADR, out at 15:58",
                 "Last-half-hour intraday momentum", "Fail", "tested", {"avgR": -0.087, "t": -3.9, "win": 41, "mkts": "0/1", "trades": 738},
                 "US100 M15 2022-26: 41% win, -0.09R per trade (t -3.9); US500 too (both -0.09R, t -5.7); M5 2025-26 -0.07R"),
 "yPd1oT23OHI": ("Day trading", "1 of 7 day-trading strategies survived its own test", "Same last-half-hour momentum idea (follow the day's move into the close), loosely stated; other rules in the video are tested families",
                 "Last-half-hour intraday momentum", "Fail", "tested", {"avgR": -0.087, "t": -3.9, "trades": 738},
                 "Tested with y9vzAlgmFvA's exact rule: US100 + US500 M15 -0.09R per trade, t -5.7. The video's other rules (gap fade, ORB, sweeps, value area) are tested families"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b31"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 31",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 31", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
