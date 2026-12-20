"""Write hunt batch 3 verdicts: tracker documents (results/yt_hunt/seed_b3/<id>.json) + registry statuses.

  python tools/yt_batch3_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 3 verdicts (results/yt_hunt/batch3_results.txt)
 "PGX-BznIm7s": ("Scalping", "64% wins on binary options", "DMI +DI/-DI cross, ADX > 20, EMA150 filter, 3-candle expiry",
                 "ADX/DMI cross + EMA150 (3-candle hold)", "Fail", "tested", {"win": 48, "trades": 14672},
                 "Price moved the right way after 3 candles only 47-48% of the time (binary needs 55.6%); loses on all 11 markets as CFD"),
 "of6vtldEeYY": ("Scalping", "84% wins, +1,851%", "UT Bot (3,5) + Donchian Trend Ribbon, stop at the signal candle, 2R",
                 "UT Bot + Donchian ribbon scalp", "Fail", "tested", {"avgR": -0.296, "t": -30.7, "win": 24, "mkts": "0/11", "trades": 17681},
                 "Loses on all 11 markets on 1-, 5- and 15-minute charts (-0.30 to -0.60R per trade)"),
 "GX3kMJI3PgU": ("Swing", "+1,778% on BTC 30-min", "RSI-adaptive T3 direction + Squeeze Momentum release, always in, reverse",
                 "RSI-adaptive T3 + Squeeze Momentum (approximate)", "Fail", "tested", {},
                 "APPROXIMATE T3 (ChartPrime formula not given): BTC 2024-26 profit factor 1.17 (video 2.06); full stake shrinks on 9 of 11 markets"),
 "yJAKpqx0kvg": ("Investing", "$10k -> $47k vs $23k for 60/40", "Max-Sharpe weights of QQQ, SPY, GLD, VNQ, TLT, re-picked each January from the past 3 years, 35% cap",
                 "Walk-forward max-Sharpe portfolio (stocks + gold + bonds + REITs)", "Pass", "tested", {},
                 "Walk-forward 2008-2026: 10.8%/yr like SPY but worst drop -29% vs -52% (Sharpe 0.94 vs 0.76); passes in 26 of 32 settings. The video's own weights used the future (look-ahead). Needs a stock/ETF broker, not XM"),
 "r-0gpBTHAKo": ("Day trading", "+2% on BTC", "1h candle >= 1.5 ATR, trade its colour, 1 ATR stop, 2 ATR target",
                 "Big-candle (ATR) momentum", "Fail", "tested", {"avgR": -0.261, "t": -60.3, "win": 25, "mkts": "0/11", "trades": 90808},
                 "Loses on all 11 markets 2016-2026; Bitcoin -0.40R per trade"),
 "hcEvf6KbCiI": ("Swing", "98% win rate (re-tested: +12%)", "SuperTrend (9, 3.9) + Trend Indicator A-V2 + QQE Mod, 2R",
                 "SuperTrend family", "Duplicate", "duplicate", {}, "SuperTrend family already tested (loses); the channel's own re-test found only +12% after 100 trades"),
 "E3McKlAp3qk": ("Day trading", "79.45% win rate, 1,000 trades", "NY 15-min opening range break + demand zone / FVG retest",
                 "Opening range + order block / FVG family", "Duplicate", "duplicate", {}, "Tested families (opening range, order blocks, FVG) all lose after costs"),
 "beR-tlTtiQg": ("Day trading", "Backtested 1,000 times (no numbers)", "Discretionary break-and-retest of key levels with FVG / volume displacement",
                 "Break-and-retest / FVG family", "Duplicate", "duplicate", {}, "Discretionary; mechanical parts are tested families; no results given in the video"),
 "-9A8qZpEPac": ("Swing", "+15.4% in 2 years on gold", "Daily gold RSI pullback with 20/50 MA alignment, structure stop, trailing",
                 "RSI pullback + MA trend family", "Duplicate", "duplicate", {}, "Tested family; only 12 discretionary trades in the video"),
 "xA4hvyLAg5c": ("Education", "Stress test of a 1,700% strategy", "Monte Carlo stress test (strategy not described)", None,
                 "Not testable", "not_testable", {}, "The strategy itself is never described; the AI tool's numbers do not add up"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b3"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 3",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 3", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
