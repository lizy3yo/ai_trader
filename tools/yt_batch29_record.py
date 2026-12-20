"""Write hunt batch 29 verdicts: tracker documents (results/yt_hunt/seed_b29/<id>.json) + registry statuses.

  python tools/yt_batch29_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 29 verdicts (results/yt_hunt/batch29_results.txt)
 "0zojFghDnsw": ("Swing", "5.3%/yr vs 15.3% buy and hold (SPY 2016-26), 69 trades, 48% win, max drawdown 17%", "Elder Triple Screen: weekly MACD histogram rising; daily 2-day Force Index EMA dips below 0 and turns up; buy stop above the prior day's high; 2 ATR initial and trailing stop; long only",
                 "Elder Triple Screen (weekly MACD-hist slope + Force Index pullback)", "Fail", "tested", {"avgR": 0.137, "t": 1.8, "win": 43, "trades": 244},
                 "SPY 1993-2026: +0.14R per trade, t 1.8, beats only 76% of random entries; 2.1%/yr vs 10.5% holding. Book version (FI2 < 0) t 1.1. 11 markets D1 both ways -0.09R, t -4.5"),
 "Z6DBjN9_CVs": ("Swing", "+28.7% in 10 years, max drawdown -18.7%, far below buy and hold (XLK)", "Elder Triple Screen: weekly MACD histogram rising; daily 2-day Force Index below 0; buy stop above the prior day's high; ATR trailing stop",
                 "Elder Triple Screen (weekly MACD-hist slope + Force Index pullback)", "Fail", "tested", {"avgR": 0.101, "t": 1.3, "win": 40, "trades": 209},
                 "Same rule as 0zojFghDnsw. XLK 1998-2026: +0.10R, t 1.3, random entries do as well (52%); 1.9%/yr vs 9.3% holding. SPY and 11 markets fail too"),
 "SeW6cWJ_m4A": ("Day trading", "Says decent results, no numbers", "4h 20 EMA rising 5 bars; 1h 5-period Force Index EMA below 0; no Monday entries; buy stop at the previous bar's high; stop lowest low of 10 bars; exit when the 4h EMA turns or on Friday (mirror short)",
                 "Elder Force Index pullback (4h trend, 1h entry)", "Fail", "tested", {"avgR": -0.114, "t": -2.7, "win": 22, "mkts": "0/1", "trades": 2690},
                 "USDJPY H1 2016-26 (video's market): 22% win, -0.11R per trade; 11 markets H1 -0.18R, 1/11"),
 "RWNf7VSJndY": ("Swing", "751 trades on 18 commodities in 5 years; profits only in strongly trending years", "Weekly COT: long if net managed money rose vs the prior report, short if it fell, only when price and net managed money correlate >= 0.5; Friday close to Friday close",
                 "COT managed-money change trend-follow", "Fail", "tested", {"t": -4.7, "mkts": "5/20", "trades": 14148},
                 "20 commodities 2006-26 (CFTC + futures prices): -0.20% per week-trade after costs, worse than a coin flip (-0.10%); t -4.7 (13-week window t -3.3, 52-week t -4.9)"),
 "UQKtdkwYJYA": ("Swing", "No edge: 886 crowded-short and 1,186 crowded-long weeks, no hold length passed its own bars", "Jason Shapiro crowding fade: large speculators' net position in the bottom (top) 10% of the last 3 years -> buy (sell) at Friday close, hold 4 weeks",
                 "COT speculator crowding fade", "Fail", "tested", {"t": -0.3, "win": 47, "trades": 626},
                 "S&P, gold, crude, euro, 10-year note 2000-2026: -0.06% per trade, t -0.3, beats 71% of random week sets; agrees with the video's own no-edge result"),
 "Sk5ymMnx38Q": ("Swing", "Net Z 0 to +2 gives the best 30-45 day forward returns; below -3 positive over 7-14 days (copper)", "COT net z-score = commercials' z minus managed money's z; long 30-45 days when 0 to +2, long 7-14 days when below -3",
                 "COT commercials-minus-managed-money z-score", "Fail", "tested", {"t": 1.8, "trades": 85},
                 "Copper 2009-26: best case (below -3, 14 days) +0.73%, t 1.8, beats 84% of random entries; 0 to +2 zone loses to random entries (19-31%); 20 commodities t <= 2.4, beats <= 33% of random"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b29"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 29",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 29", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
