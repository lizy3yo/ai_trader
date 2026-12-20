"""Write hunt batch 14 verdicts: tracker documents (results/yt_hunt/seed_b14/<id>.json) + registry statuses.

  python tools/yt_batch14_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 14 verdicts (results/yt_hunt/batch14_results.txt)
 "N7PnyY132fk": ("Investing", "Long 7th-last day -> month end 5.45%/yr (28% invested); long + short 10.25%/yr", "TLT: buy at the close of the 7th-last trading day, sell at the month's last close; short from month end to day 7",
                 "Treasury end-of-month seasonal", "Pass", "tested", {"trades": 292, "t": 3.8, "cagr": 4.9, "dd": -15},
                 "Same family as the batch-12 bond pass, and it confirms it: TLT long from the 7th-last day 2002-2026 +0.41% per trade, t 3.8, 4.9%/yr, worst drop -15% (hold TLT 3.5%/yr, -48%). With the short leg 8.3%/yr but the short leg alone is fragile"),
 "AX8g8iy1CJE": ("Investing", "Santa +1.34%, Russell rebalance +1.3%, Easter +0.35%, Thanksgiving +0.3%, turn of month +0.6% per trade", "Five calendar windows on the S&P / Russell 2000",
                 "Holiday and calendar seasonals", "Fail", "tested", {"trades": 34, "t": 2.8},
                 "None clears the bar: Russell rebalance on IWM +1.4% per window, t 2.8 (beats 99% of random windows but only 27 years); SPY Santa t 2.6 (beats 91%); Easter t 1.7; Thanksgiving t 0.5"),
 "w_KO5txpSD8": ("Swing", "+42% in 2018, +82% in 2020; author could not find a profitable 2010-2020 version", "Buy SPXU (3x short S&P) on the 2nd bullish Heikin Ashi candle above SMA9; out on the first bearish candle, 7th candle, SMA8 break, +22% or a 3% trail",
                 "Inverse-ETF shorting with Heikin Ashi", "Fail", "tested", {"trades": 295, "t": -2.0, "win": 28},
                 "2010-2026 on a synthetic SPXU: 295 trades, -0.66% per trade, -91% compounded"),
 "9AAghPcWFQ4": ("Swing", "SMA 2/116 cross: 76%/yr vs 21%/yr buy-and-hold (grid-searched)", "Long BTC when SMA2 > SMA116, short when below (2.5x / 4.5x leverage)",
                 "Moving-average cross on Bitcoin", "Fail", "tested", {"trades": 38, "t": 1.3},
                 "With XM costs + swaps at 1x: long + short -7%/yr; long-only +68%/yr vs holding BTC +64%/yr (trade t 1.3); neighbours 2/150, 5/116, 10/116 trail buy-and-hold - the 2/116 pick is curve-fitted"),
 "UUuXG53SjlI": ("Day trading", "$1,000 -> $126,000 on gold 2020-25 (with today's swap rate)", "Short gold one minute before the Wednesday close, cover after the reopen, collect the triple swap",
                 "Triple-swap capture", "Fail", "tested", {"trades": 72, "t": -3.3, "win": 18},
                 "XM gold M5 2025-26: the reopen spread (~$40/lot) plus the price move cost $180/lot on average vs a $50 triple swap -> -$130/lot per Wednesday, 18% winners"),
 "HjpJEIV3-mA": ("Day trading", "~11 hand-scrolled trades, no losses (title says 95%)", "BTC 1h: sweep of 2+ wicks at the last swing, pin bar back inside -> stop entry, 1:1",
                 "Liquidity sweep + pin bar", "Duplicate", "duplicate", {}, "SMC liquidity-sweep and false-breakout families already tested (fail)"),
 "PFrhmzC7Wtw": ("Investing", "USD (2x semis) best: $10k -> $662k in 10 years; TECL, SOXL, TQQQ next", "Buy-and-hold of 11 leveraged ETFs (no rule)",
                 "Leveraged ETF buy-and-hold ranking", "Duplicate", "duplicate", {}, "A hindsight ranking, not a rule; leveraged buy-and-hold already covered (TQQQ tests)"),
 "8ODovXCS8E4": ("Swing", "44/109 SMA on BTC: +431% vs +1,299% holding (software demo)", "Bitcoin 44-day / 109-day SMA cross",
                 "Moving-average cross on Bitcoin", "Duplicate", "duplicate", {}, "Run as a check in 9AAghPcWFQ4: +40%/yr vs holding +62%/yr"),
 "2zx8Y0fMOFU": ("Investing", "Own system 1.8%/yr vs 14.8% buy-and-hold after a 10-year test", "Not disclosed (essay on overfitting)", None,
                 "Not testable", "not_testable", {}, "No rules given"),
 "2ofwLpNlKsc": ("Day trading", "-", "-", None, "Not testable", "not_testable", {}, "No speech in the audio"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b14"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 14",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 14", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
