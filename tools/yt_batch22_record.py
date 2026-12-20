"""Write hunt batch 22 verdicts: tracker documents (results/yt_hunt/seed_b22/<id>.json) + registry statuses.

  python tools/yt_batch22_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 22 verdicts (results/yt_hunt/batch22_results.txt)
 "_ILiB79RoVY": ("Swing", "+151% in one year, 168 trades, 39% win, PF 2.8, drawdown 9.3% (one-year MT5 test, settings hidden)", "Trade gold when its price in several other currencies (JPY, EUR, GBP, CHF, AUD) breaks a multi-day high or low together; ATR stop, trailing exit",
                 "Gold multi-currency breakout (Gold Concord)", "Fail", "tested", {"avgR": 0.061, "t": 1.3, "win": 35, "mkts": "1/1", "trades": 566},
                 "GOLD H1 2010-26: 4-of-5-currency breakout +0.03 to +0.06R (t 0.8-1.3); the plain dollar breakout does better (+0.12R, t 3.2), so the 'concord' filter only removes good trades. That plain breakout is the gold trend family already found (WHAT_WORKS 2B)"),
 "qDtlJZE3Bvo": ("Day trading", "Opening-candle fade: PF 1.26 before fees, 0.98 after (the video's own BTC test)", "First 15-min candle: red -> limit buy at its low, green -> limit sell at its high (within 90 min); target 38.2% of the range, stop twice the target",
                 "Opening-range / first-candle family", "Fail", "tested", {"avgR": -0.079, "t": -3.0, "win": 61, "mkts": "0/2", "trades": 747},
                 "US100 + US500 M15 2022-26: 61% win but -0.08R per trade (t -3.0) after XM costs; agrees with the video"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b22"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 22",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 22", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
