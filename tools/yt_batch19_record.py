"""Write hunt batch 19 verdicts: tracker documents (results/yt_hunt/seed_b19/<id>.json) + registry statuses.

  python tools/yt_batch19_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 19 verdicts (results/yt_hunt/batch19_results.txt)
 "PSbjFBGT42U": ("Scalping", "Profitable every year 2021-26, 3.7% max drop at 1% risk (no costs stated)", "Short only: at the 09:30 NY open, price is above its level 3 hours earlier but below EMA150; first red 5-min bar in the first 15 minutes -> short, 3 ATR stop and 3 ATR target",
                 "Gold NY-open fade", "Fail", "tested", {"avgR": 0.093, "t": 0.8, "win": 52, "mkts": "1/1", "trades": 50},
                 "GOLD M5 2025-26 +0.04R (26 trades, t 0.2); M15 2022-26 proxy +0.09R (50 trades, t 0.8): too few trades and far from significant"),
 "laNeMMUs5Uo": ("Swing", "56 trades 2008-2026 on yen futures, ~70% winners, max drawdown 4.5%", "SMA60 slope turns positive with the close above SMA60 -> buy next open; stop 320 ticks, target 160 ticks; exit after a close above the prior bar's high",
                 "SMA60 slope turn", "Fail", "tested", {"avgR": -0.076, "t": -1.5, "win": 62, "mkts": "0/1", "trades": 104},
                 "Yen (short USDJPY) D1 2008-26: 104 trades, 62% win, -0.08R; long on 11 markets D1 +0.01R, t 0.8. High win rate from the small target, no edge"),
 "i_mNexA_9TU": ("Swing", "4h version +$348k on 10 futures, but $224k from the Nasdaq; 1h no better than random (the video's own test)", "Line through the last two swing highs / lows; a close through the line enters, the opposite line is the trailing stop; no target",
                 "Trendline break", "Fail", "tested", {"avgR": -0.073, "t": -12.2, "win": 34, "mkts": "0/11", "trades": 45084},
                 "11 markets H4 -0.07R (0/11 positive; US100 -0.02R), H1 -0.12 to -0.16R; 3- and 5-bar swings both lose. Agrees with the video: no edge beyond one market's rally"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b19"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 19",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 19", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
