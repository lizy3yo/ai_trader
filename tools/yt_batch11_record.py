"""Write hunt batch 11 verdicts: tracker documents (results/yt_hunt/seed_b11/<id>.json) + registry statuses.

  python tools/yt_batch11_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 11 verdicts (results/yt_hunt/batch11_results.txt + batch11_robust.txt)
 "DhnwMO6bjQg": ("Swing", "BTC 4H: $1,000 -> ~$10-12k, 137 trades, Sharpe 1.3", "Close above Keltner (EMA24 + 2 ATR) -> buy; sell after a close below the EMA middle line; long only, no stop",
                 "Keltner breakout, middle-line exit (crypto)", "Pass", "tested", {"avgR": 1.103, "t": 4.9, "win": 41, "mkts": "2/2", "trades": 412},
                 "PASS on BTC + ETH H4: +1.1R per trade (R = 2 ATR), t 4.9; survives length 12/36, x1/x3, spread x2, 8h bars, a late fill; beats 100% of random long entries (+0.2R). Weaker second half (+0.47R); 45% of its trades overlap the batch-4 crypto Bollinger pass (same crypto-trend edge). Fails on the other 9 markets. Min account ~$840 for BTC at 2% risk"),
 "SXXv3uuc_XQ": ("Swing", "SPY 1993+: 353 trades, +0.5% per trade, 5.5%/yr in market 14%", "Volume RSI(5) below 20 -> buy at the close; sell when the close is above yesterday's high",
                 "Index dip-buying (RSI(2) family)", "Duplicate", "duplicate", {"trades": 122},
                 "Works on SPY (122 trades, +0.98% per trade, t 4.5, 81% win) and QQQ (t 5.6), but it is the same family as our already-proven S&P RSI(2) dip-buyer; with XM tick volume on 11 markets it does nothing (t 0.4)"),
 "q3I0PN12axM": ("Swing", "Backtest on DOGE 2025 ($4,217 profit claimed in title)", "CCI(25) and CCI(50) above zero and close above EMA34 -> long; 2 ATR stop, 3 ATR target (mirror)",
                 "Double CCI trend filter", "Fail", "tested", {"avgR": -0.067, "t": -6.1, "win": 38, "mkts": "0/11", "trades": 12293},
                 "11 markets H4 -0.07R per trade, H1 -0.14R; loses everywhere"),
 "7u41sM2vyjo": ("Day trading", "+272%, 57% win, PF 1.88 on one altcoin 15-min", "Follow Line flips up, above HMA(60), Choppiness < 40 -> buy; 2% stop, half at +4%, rest at +8% (mirror)",
                 "Follow Line + HMA + Choppiness", "Fail", "tested", {"avgR": -0.139, "t": -2.1, "win": 31, "mkts": "0/2", "trades": 525},
                 "BTC + ETH M15 -0.14R per trade; 11 markets -0.13R; the video's coin was cherry-picked from a spreadsheet"),
 "mUPzr5MSWjg": ("Swing", "Clean curve, max drawdown 6% (Russell 2000)", "Stock closes > 20% below its open (price > $3) -> buy at the close, sell next open; 5 a day max",
                 "Overnight bounce after an intraday crash", "Not testable", "not_testable", {"trades": 185},
                 "Built for small caps (Russell 2000, no data). On today's S&P 500 stocks: only 185 cases in 31 years, +2.4% per trade, t 2.9 (58% win) - interesting but too few and survivorship-biased"),
 "JDcBmM-FLV0": ("Swing", "33% of 1,848 walk-forward runs profitable (44 futures markets)", "Close back above the lower Keltner band -> long, back below the upper -> short; always in",
                 "Band re-entry fade (Bollinger mean-reversion family)", "Duplicate", "duplicate", {}, "Mean-reversion family already tested; Kevin Davey's own walk-forward rejects it"),
 "P7kjwBRXRrM": ("Swing", "No results shown", "GBPUSD 4H: close below MA10 - 1 ATR above the 200 MA -> buy; 1 ATR stop; exit above the middle",
                 "Band mean reversion with trend filter", "Duplicate", "duplicate", {}, "Bollinger mean reversion with a trend filter already tested (fails)"),
 "-yyNmg1-98U": ("Scalping", "+9% in 100 trades, win rate under 50% (author: would not recommend)", "BTC 5-min: Parabolic SAR buy signal above EMA200 with above-average volume, swing stop, 1-1.5R",
                 "Parabolic SAR flip", "Duplicate", "duplicate", {}, "Parabolic SAR family tested in batch 10 (fails)"),
 "NyvMgz7RgFE": ("Investing", "QQQ beat SCHD over 10 years", "None (chart comparison)", None, "Not testable", "not_testable", {}, "No rule; a two-ETF comparison"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b11"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 11",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 11", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
