"""Write hunt batch 9 verdicts: tracker documents (results/yt_hunt/seed_b9/<id>.json) + registry statuses.

  python tools/yt_batch9_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 9 verdicts (results/yt_hunt/batch9_results.txt)
 "BlfuQ1GmtWw": ("Scalping", "+47% in 100 trades, 49% win at 2R (EURUSD/GBPUSD 3-min)", "Above the 600 EMA (5-min), pullback to VWAP while the Alligator is reverse-aligned, first close back over the teeth -> enter; swing stop, 2R",
                 "VWAP + EMA + Williams Alligator pullback", "Fail", "tested", {"avgR": -0.402, "t": -14.3, "win": 20, "mkts": "0/2", "trades": 1870},
                 "EURUSD+GBPUSD M5 -0.40R per trade, M1 -0.77R; loses on all 11 markets; win rate 8-23%, not 49%"),
 "rq1wFHNfCZs": ("Swing", "800% on BTC 1h, 40% win", "Close above 30 bars ago + ADX(14) > 50 + above SMA200 -> long (mirror); exits not spoken",
                 "ADX > 50 trend filter swing", "Fail", "tested", {"avgR": 1.278, "t": 2.0, "win": 24, "mkts": "1/1", "trades": 136},
                 "BTC H1 +1.3R per trade but t 2.0 and mostly in the first half; with a different exit +0.5R, t 2.0; 11 markets break even (t 0.4-0.9)"),
 "-f4D_rf64xM": ("Day trading", "Own test: EURUSD H1 238 trades, 31.9% win, -20.7%", "RSI(14) crosses its EMA(50) with both above 50, bullish engulfing within 3 bars -> enter; 5-bar stop, 2R (mirror)",
                 "RSI signal-line cross + engulfing", "Fail", "tested", {"avgR": -0.121, "t": -1.3, "win": 30, "mkts": "0/1", "trades": 234},
                 "Our engine reproduces the video's own test (234 trades, 30% win, about -25%); full history and 11 markets lose too"),
 "B60b_zN-3nE": ("Swing", "Quadrupled $10k in 5 years on gold H4 (2% risk)", "Gold H4: 12/8 swing point, armed once price moves 0.65% away, stop order at the swing, 0.5% stop, 6R, stop to entry at 1R",
                 "Swing-point breakout with distance filter", "Fail", "tested", {"avgR": -0.438, "t": -7.8, "win": 11, "mkts": "0/1", "trades": 804},
                 "Gold H4 -0.44R per trade (last 5 years -0.32R); worse than a coin flip; all 11 markets lose"),
 "SmNDORcmGgo": ("Scalping", "Works ~85% of the time (no stats)", "Session high/low sweep, then a body close through the last 5-min FVG, stop at that candle, target the other session extreme",
                 "SMC / ICT liquidity sweep + FVG", "Duplicate", "duplicate", {}, "SMC/ICT family already tested (fails)"),
 "vuEevqmQHOc": ("Day trading", "Own test: 443 trades, -31R, PF 0.89 (NQ/ES 2024-2026)", "Liquidity sweep, 5-min BOS or inverse FVG, 1-min entry, target the other liquidity",
                 "SMC / ICT liquidity sweep + FVG", "Duplicate", "duplicate", {}, "SMC/ICT family already tested; the video's own honest test also loses"),
 "yUVWTGjakrk": ("Swing", "25% CAGR on Indian ETFs 2021-2026", "20-day high breakout above a rising SMA50 with volume above average, 2 ATR stop, 10-day-low trailing exit, 2 positions",
                 "Donchian breakout", "Duplicate", "duplicate", {}, "Donchian 20/10 family already tested; Indian ETF data not available; audio garbled"),
 "uUouYUUbfCc": ("Scalping", "4 wins in one week (no stats despite the title)", "First 5 minutes set the bias and zone; break, retest and a strong candle -> enter; 2R; no trades after 11:00",
                 "First candle / opening range + retest", "Duplicate", "duplicate", {}, "First-candle and break-and-retest families already tested; the confirmation candle is discretionary"),
 "GJPLOGCC7t4": ("Swing", "93% win, 2-5% a month selling puts", "Sell 30-45 day puts near the lower Bollinger band, covered calls after assignment (the wheel)", None,
                 "Not testable", "not_testable", {}, "Needs historical options prices on single stocks"),
 "e68P0XPzVpg": ("Day trading", "6,702 trades, equity 150k -> 55k (author: terrible)", "Shown only on screen", None,
                 "Not testable", "not_testable", {}, "No rule spoken; the author reports a large loss"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b9"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 9",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 9", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
