"""Write hunt batch 12 verdicts: tracker documents (results/yt_hunt/seed_b12/<id>.json) + registry statuses.

  python tools/yt_batch12_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 12 verdicts (results/yt_hunt/batch12_results.txt + batch12_robust.txt)
 "pgZaqAC7_ks": ("Investing", "Long end-of-month 4%/yr (11% in market); long + short 9%/yr vs buy-and-hold TLT", "TLT: buy at the close of the 4th-last trading day, sell at the month's last close; (short from month end to day 7)",
                 "Treasury end-of-month seasonal", "Pass", "tested", {"trades": 292, "t": 3.8, "win": 61, "cagr": 3.5, "dd": -13},
                 "PASS for the long leg: TLT 2002-2026, 292 trades, +0.30% per trade, t 3.8, 3.5%/yr while invested only 14% of the time, worst drop -13% (holding TLT: 3.5%/yr, -48%). Holds with the 3rd/5th-last day, on IEF (t 4.2), beats 99.9% of random 4-day windows; nothing on 1-3y bonds (SHY). The short start-of-month leg is fragile (t 1.5-2.2). Needs an ETF or bond-futures broker"),
 "HClGJJgzv4U": ("Swing", "SPY 1993+: 10.6%/yr vs 9.8% hold, 24% in market, max drawdown 24%", "Monday close below Friday's -> buy at the close; sell when the close is above yesterday's high or after 5 days",
                 "Index dip-buying (RSI(2) family)", "Duplicate", "duplicate", {"trades": 695, "t": 5.2, "win": 71},
                 "Works: SPY 695 trades, +0.40% per trade, t 5.2, 71% win, 8.2%/yr with a -24% worst drop (QQQ t 3.1). Same S&P dip-buying family as our proven RSI(2) bot, so not a new strategy"),
 "jru82ZF1BKo": ("Swing", "NQ daily 2010-26: 119 trades, 66% win, +$315,835 on 1 contract", "Yesterday was the narrowest range of 7 days and today closes above its high -> buy next open; 3 ATR stop; exit after 21 days",
                 "NR7 narrow-range breakout", "Fail", "tested", {"avgR": 0.223, "t": 2.5, "win": 64, "mkts": "1/1", "trades": 113},
                 "US100 D1 +0.22R per trade, t 2.5 (close to the video, but not enough trades to prove it); 11 markets +0.04R, t 1.9"),
 "OX2w8nGU1V4": ("Investing", "Window days +0.09%/day vs +0.02% others, but dead since 2000 (S&P 1970-2026)", "Hold the S&P only from the close before the last trading day to the close of day 3",
                 "Turn-of-the-month effect", "Fail", "tested", {"trades": 406, "t": 2.0, "win": 56},
                 "SPY 1993-2026 +0.21% per window, t 2.0; QQQ t 1.7; only 2.3%/yr in total - agrees with the video that the edge has faded"),
 "qOsjfj5z_58": ("Swing", "About 80 trades, +$400 on $1,000 legs, not tradable (author)", "Cointegrated S&P 500 pairs, 30-day rolling hedge ratio, enter at z +-1.5, exit at 0.5",
                 "Pairs trading (cointegration)", "Fail", "tested", {"trades": 1655, "t": 0.9, "win": 48},
                 "Walk-forward on S&P 500 stocks 2006-2026 (pairs re-picked every 6 months, no hindsight): 1,655 trades, +0.06% per trade, t 0.9 - no edge after costs"),
 "Gr1UfCgn9DA": ("Day trading", "42% win at 2R, +26% (no costs)", "TTM Squeeze momentum crosses zero in the direction of the 200 EMA; 2 ATR stop, 2R",
                 "TTM Squeeze momentum cross", "Fail", "tested", {"avgR": -0.043, "t": -2.6, "win": 33, "mkts": "4/11", "trades": 7344},
                 "11 markets H4 -0.04R per trade, H1 -0.11R"),
 "S08cufT-FgQ": ("Day trading", "Own honest test: 1,375 trades, PF 0.91 (gaps fill 60% of the time but not after you get in)", "Fade a 0.05-0.3% S&P opening gap at the second 5-min bar, target yesterday's close, out by 10:30",
                 "Opening gap fade", "Fail", "tested", {"avgR": -0.111, "t": -1.7, "win": 45, "mkts": "0/2", "trades": 194},
                 "US500 + US100 M5 -0.11R per trade - agrees with the video: a fill rate is not an edge"),
 "XLl4BaM3t1o": ("Day trading", "3 example trades (no backtest numbers)", "Daily inside bar that is also the narrowest of 4 days -> stop orders at its high/low, 1:1",
                 "Inside bar (NR4)", "Duplicate", "duplicate", {}, "Inside-bar family tested in batch 10 (fails)"),
 "ezFVU_rZgKk": ("Swing", "7 replay trades, +4% (GBPJPY daily)", "Break and retest of a level above the 200-day MA; trail the stop one R behind the best R reached",
                 "Break and retest", "Duplicate", "duplicate", {}, "Discretionary break-and-retest; family already tested (fails)"),
 "BD0KOQSnMvg": ("Swing", "13 round trips since 2013, all winners (proprietary)", "VIX term-structure spike then calm-down signal (rules hidden, sold via webinar)", None,
                 "Not testable", "not_testable", {}, "Rules not disclosed"),
 "hUVjT0I--CM": ("Investing", "4 of 4 halving cycles won, $1 -> ~$79,000 before fees", "Buy Bitcoin 500 days before each halving, sell 500 days after", None,
                 "Not testable", "not_testable", {}, "Only 4 trades in 14 years; the video itself says that proves nothing and the gains shrink every cycle"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b12"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 12",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 12", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
