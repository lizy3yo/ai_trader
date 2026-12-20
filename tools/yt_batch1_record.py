"""Write hunt batch 1 verdicts: tracker documents (results/yt_hunt/seed_b1/<id>.json) + registry statuses.

  python tools/yt_batch1_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # id: (style, claim, rule, family, verdict, status, result fields, note)
 "4FVSFume6TE": ("Swing", "+135% on NQ, 26 years", "Williams %R(14) back above -90, close > SMA100, 2 ATR stop, 21-day exit",
                 "Williams %R(14) pullback + SMA100 + 21-day exit", "Fail", "tested",
                 {"avgR": -0.019, "t": -0.4, "win": 41, "mkts": "5/11", "trades": 723},
                 "Loses on 11 markets (Nasdaq alone -0.044R on 60 trades)"),
 "eV8YhMUpk3Q": ("Swing", "Profit factor 3, max drop 14%", "SPY 15-day closing low + worst 1-day return of 10 days + above SMA200; sell on a close above yesterday's high",
                 "S&P short-term dip-buy (same family as the proven S&P dip-buyer)", "Duplicate", "duplicate",
                 {"win": 74, "trades": 130},
                 "Reproduces on SPY 1993-2026: 74% wins, +0.69% per trade, profit factor 2.9, but only 2.7%/yr (in the market 6% of the time). Same idea as our proven S&P dip-buyer; on 11 XM markets +0.026R (t 1.4)"),
 "JTyhFfWwhZE": ("Day trading", "9-year backtest", "Nifty 20-SMA cross buying ATM options (5-minute)", None, "Not testable", "not_testable",
                 {}, "Hindi/English audio; transcript too garbled for exact rules; needs Nifty options data. The video itself reports a large loss"),
 "JV8OATzSU_I": ("Day trading", "Only USDJPY held up out of sample", "London open breakout of the 6 hours before, stop other side, 2R, flat by 11:00 NY",
                 "London open range breakout on forex", "Fail", "tested",
                 {"avgR": -0.032, "t": -3.0, "win": 40, "mkts": "3/8", "trades": 11573, "best_session": "Overlap 08-12 NY"},
                 "Loses on 7 FX majors + gold 2016-2026 (GBPUSD +0.075R, USDJPY +0.014R)"),
 "Kusoick5r0s": ("Swing", "100% win rate, +85% on oil", "Monday 4h bounce below EMA50, +1% target, out Friday",
                 "Monday dip-buy below EMA50", "Fail", "tested",
                 {"win": 58, "trades": 6581, "mkts": "3/11"},
                 "-0.06% per trade on 11 markets (S&P +0.19%, Nasdaq +0.33%, forex negative); 2% stop version also loses"),
 "dMOwMyfYIdA": ("Investing", "79% win rate", "Hold the S&P only November-April",
                 "Sell in May (seasonal S&P timing)", "Fail", "tested", {},
                 "SPY 1993-2026: 6.5%/yr vs 10.6% buy-and-hold; smaller worst drop (-34% vs -55%) but lower Sharpe (0.66 vs 0.76)"),
 "9KMY1v9nA7M": ("Scalping", "1,500 trades a year", "Nasdaq 1-min: beyond VWAP -1 SD, close back through a gap, 25-pt stop, 100-pt target",
                 "VWAP band + gap close-through scalp (NY morning)", "Fail", "tested",
                 {"avgR": -0.188, "t": -2.6, "win": 17, "mkts": "0/1", "trades": 606},
                 "Loses on 5-minute (2025-26) and 1-minute (Aug-Nov 2026); the gap part is the tested FVG family"),
 "2WSUCP-m6wA": ("Trend", "+5,883%, profit factor 1.58", "3 bullish 8h candles + rising EMA200, exit when RVGI(10) drops below 0",
                 "3-candle momentum + EMA200 + RVGI exit", "Fail", "tested",
                 {"win": 41, "trades": 422},
                 "BTC/ETH +3.1% per trade (PF 2.0) but the edge faded (2nd half +0.6% / +0.1%), below buy-and-hold, and worse than random entries on 10 other markets"),
 "7G8HOUttqIw": ("Swing", "Best of 4,360 SPY strategies; nothing survives correction", "SPY z-score(5) below -1, exit when back to 0",
                 "S&P short-term dip-buy (same family as the proven S&P dip-buyer)", "Duplicate", "duplicate",
                 {"win": 68, "trades": 788},
                 "SPY 1993-2026: 68% wins, +0.27% per trade, profit factor 1.5, 5.9%/yr in the market 23% of the time. Same family as our proven S&P dip-buyer"),
 "XGD4AULgeTU": ("Investing", "~9%/yr, -24% worst drop", "50% VTI / 30% BND / 20% VXUS, rebalanced yearly",
                 "Bogleheads 3-fund portfolio", "Fail", "tested", {},
                 "2011-2026: 8.6%/yr, worst drop -25%, Sharpe 0.84 vs SPY 13.4%/yr, -34%, 0.97. Safer but earned less than the S&P"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b1"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 1",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 1", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
