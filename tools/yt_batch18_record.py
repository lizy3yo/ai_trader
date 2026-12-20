"""Write hunt batch 18 verdicts: tracker documents (results/yt_hunt/seed_b18/<id>.json) + registry statuses.

  python tools/yt_batch18_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 18 verdicts (results/yt_hunt/batch18_results.txt + batch18_robust.txt)
 "VNQbHIa5KE8": ("Day trading", "'90% win rate' (hand-picked example days only)", "In a 15-min EMA 20/50/100/200 trend, price pokes the opposite side of the 9:30-9:45 range, Williams VIX Fix fades from green -> enter on a close beyond that bar, stop at the day's extreme, target the other side of the range",
                 "Failed opening-range fade + Williams VIX Fix", "Fail", "tested", {"avgR": -0.006, "t": -0.1, "win": 70, "mkts": "1/2", "trades": 122},
                 "US100 + US500 M5 2025-26: 70% win but -0.01R per trade (t -0.1); M15 2022-26 61% win, -0.14R. High win rate, no edge after the spread"),
 "16kGbl7p2JY": ("Swing", "Own test: Square of 9 levels -0.01R over 9,360 trades; best gold daily subset +1.0R (cherry-picked)", "Gann Square of 9 levels (sqrt(swing) +- k/4)^2 from the last swing; bar trades through a level and closes back -> enter, stop 0.5 ATR beyond, 2R, 30-bar time stop",
                 "Gann Square of 9 levels", "Fail", "tested", {"avgR": -0.05, "t": -2.8, "win": 35, "mkts": "2/11", "trades": 5645},
                 "11 markets: H1 -0.14R, H4 -0.09R (also with EMA200), D1 -0.05R; no better than random entries. Agrees with the video's own test"),
 "QR-V3hmMPfU": ("Swing", "Same video re-uploaded (English channel)", "Gann Square of 9 levels from the last swing (same as 16kGbl7p2JY)",
                 "Gann Square of 9 levels", "Duplicate", "duplicate", {}, "Re-upload of 16kGbl7p2JY (tested in batch 18: fail)"),
 "3FOB45B8IAk": ("Investing", "Weekly version 6.2%/yr since GLD's start; weaker last 20 years", "Hold gold only when both gold's and 10-year Treasuries' 12-month returns are positive, else T-bills; checked monthly",
                 "Gold trend with a Treasury filter", "Fail", "tested", {"t": None},
                 "GLD 2005-26: 6.7%/yr, -34% vs holding 7.4%, -46% (passes as tested) but survives only 3 of 7 checks: 9-month, TLT, weekly and 2016-26 versions fail. Fragile"),
 "AQV4B8jR9Rw": ("Investing", "Vol-targeted risk parity beat the S&P with far smaller drops", "SPY/TLT/GLD weighted inverse to 60-day volatility, whole portfolio scaled to 10% yearly volatility (max 2x), rebalanced monthly",
                 "Risk parity with volatility targeting", "Pass", "tested", {},
                 "2007-26: 10.8%/yr, -21% worst drop, Sharpe 0.95 vs SPY 10.6%, -55%, 0.73 and 60/40 8.4%, -30%. Survives 7 of 10 checks (12% target, 20-day, 1.5x, +1.5% borrow, no gold); trails SPY in 2017-26 (10.3% vs 14.1%). Close cousin of the batch-3 max-Sharpe pass. Needs an ETF broker with margin"),
 "C_h6WzGDyuA": ("Investing", "Crypto weekly momentum 954% total vs S&P 107%, 68% drop (half from 2021)", "Each week hold a coin only if its trailing 4-week return is positive, else cash",
                 "Crypto 4-week momentum", "Fail", "tested", {},
                 "BTC/ETH spot passes at 4 weeks, but with XM swaps BTC fails and only 7 of 16 checks hold; month-by-month correlation +0.74 with the Keltner pass = the same crypto-trend edge already found"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b18"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 18",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 18", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
