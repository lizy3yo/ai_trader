"""Write hunt batch 13 verdicts: tracker documents (results/yt_hunt/seed_b13/<id>.json) + registry statuses.

  python tools/yt_batch13_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 13 verdicts (results/yt_hunt/batch13_results.txt)
 "aVRDVXtBUmg": ("Investing", "Volatility switch: $1 -> $1,113 since 1999 (beats QQQ in 99.5% of bootstraps); 200-day rule $19; crash rule loses", "Hold 3x QQQ while 20-day volatility is under 30% a year, else cash (also: S&P 200-day with 4% buffer; buy 3x after a 25% drop)",
                 "Leveraged-ETF volatility switch", "Watch", "tested", {"cagr": 28.1, "dd": -77, "sharpe": 0.76},
                 "1999-2026: 28%/yr vs QQQ 8%/yr, Sharpe 0.76 vs 0.46, so it clears our bar - but the worst drop is still -77% (2007-09), it loses to plain QQQ on risk since 2010 (Sharpe 0.97 vs 1.03, drop -65% vs -35%), fails on the S&P, and the 35% setting fails. Mostly the dot-com escape. Crash-buying rule: -4%/yr"),
 "Jano-r0IwI8": ("Investing", "79 of 97 years up (81%) since 1928", "Hold the S&P from Dec 20 to Jan 7",
                 "Santa Claus rally (calendar)", "Fail", "tested", {"trades": 33, "t": 3.1, "win": 82},
                 "SPY 1993-2026: 33 years, +1.18% per window, 82% up, but random 12-day windows average +0.40% and the Santa window beats only 91% of them; QQQ t 1.9. Midterm Sep-Jul hold up 8/8 times since 1994 but 8 cases prove nothing"),
 "VpiNOEPbgss": ("Swing", "OPEX week +0.25% per week, 2.3%/yr; recent years poor", "Buy SPY Monday of options-expiration week, sell Friday (close or open); short the expiration day",
                 "Options-expiration week (calendar)", "Fail", "tested", {"trades": 406, "t": 0.9, "win": 54},
                 "SPY Mon -> Fri close +0.10% per week (the average SPY week is +0.22%); Friday-open exit t 2.4 fading in the second half; short OPEX day t 1.1"),
 "YB45lDG3FTc": ("Swing", "1 ETH -> 2.01 ETH vs 80% for holding BTC (2023-24, no fees)", "Hold BTC when the BTC/ETH ratio falls below mean - 1 sd (30 days), ETH when it rises above mean + 2 sd",
                 "BTC/ETH ratio switching", "Fail", "tested", {"cagr": 51.9, "dd": -94},
                 "Full history: 52%/yr with a -94% worst drop vs holding ETH 78%/yr (-94%) or BTC 59%/yr (-83%); worse than either coin"),
 "RX-yyFHVwdk": ("Swing", "Smooth curve, low drawdown on indices (no numbers)", "After 4 lower daily highs, buy stop at the previous day's high, out at the close (mirror shorts)",
                 "Lower-highs intraday reversal", "Fail", "tested", {"avgR": 0.043, "t": 2.2, "win": 55, "mkts": "7/9", "trades": 1069},
                 "9 stock indices longs +0.04 ATR per trade, t 2.2 (7/9 positive); shorts lose; 11 markets lose"),
 "QGuOSx6CItg": ("Swing", "630 trades, 59% win; every hard stop made it worse", "Paid 'Slingshot Squeeze' entry, exit when the squeeze fires", None,
                 "Not testable", "not_testable", {}, "Entry signal is a paid indicator"),
 "Z6TJR2U3EiI": ("Day trading", "Own test of 3,465 trades: no gap rule beats random (fade -0.01R)", "Fade gaps at the open / after a stall, or gap-and-go on a break of the first candle",
                 "Gap fade / gap-and-go", "Duplicate", "duplicate", {}, "Gap-fade and first-candle families already tested; the video's own test agrees: no edge"),
 "obxfqsc03iQ": ("Day trading", "Own test: only 4 of 21 runs survive costs (2018-2026, 7 markets)", "Squeeze momentum: trade the histogram direction when the squeeze releases",
                 "TTM squeeze momentum", "Duplicate", "duplicate", {}, "TTM squeeze family tested in batch 12 (fails); the video's own honest test agrees"),
 "gOQ-8waQeJE": ("Swing", "10 oz gold -> 13.1 oz in 2025", "Swap gold/silver on Bollinger + RSI extremes of the hourly ratio (no settings given)",
                 "Ratio mean reversion", "Duplicate", "duplicate", {}, "Mean-reversion family; no settings and one year only"),
 "oaBtdQRt0eA": ("Swing", "+14.4% in a month from CFD financing (live diary)", "Hold CFDs that pay overnight financing (short natgas, long oil), rebalance monthly", None,
                 "Not testable", "not_testable", {}, "Discretionary; needs historical broker financing rates"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b13"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 13",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 13", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
