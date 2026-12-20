"""Write hunt batch 8 verdicts: tracker documents (results/yt_hunt/seed_b8/<id>.json) + registry statuses.

  python tools/yt_batch8_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 8 verdicts (results/yt_hunt/batch8_results.txt)
 "f5ZW47Wlaek": ("Day trading", "About 48% win rate in 100 trades", "Close breaks the latest Williams fractal high above the 200 MA (fractal candle also above), stop under the latest down fractal, 1.5R (mirror short)",
                 "Fractal breakout + 200 MA", "Fail", "tested", {"avgR": -0.11, "t": -11.6, "win": 37, "mkts": "0/11", "trades": 16129},
                 "H1 on 11 markets -0.11R per trade, M15 -0.21R; every target (1R, 1.5R, 2R) loses on every market"),
 "shd6ppFh-fI": ("Day trading", "Own test: sells 34% win (+32 points), buys 26% win (+2 points)", "5 EMA alert candle (whole candle away from EMA5), stop-order entry through its far side, stop at its other side, 3R (shorts 5-min, longs 15-min)",
                 "5 EMA alert candle (Power of Stocks)", "Fail", "tested", {"avgR": -0.287, "t": -8.2, "win": 20, "mkts": "0/1", "trades": 1750},
                 "Audio garbled, so the widely published rules were used. S&P M5 shorts -0.29R, M15 longs -0.20R; Nasdaq and all 11 markets lose too"),
 "Wccqx7UjS_8": ("Day trading", "516 trades, -6.1% after costs (PF 0.98)", "Midnight-7am London range on EURUSD H1, first close outside it 7-11am, stop at the other side, 1R target, out at 16:00",
                 "London / Asian range breakout", "Duplicate", "duplicate", {}, "London breakout tested in hunt batch 1 (fails); the video's own real-cost test agrees (loses)"),
 "PO_4rIQtF1I": ("Trend", "-38% (11 markets) and -58% (26 markets), 2020-2026", "Original Turtle rules: 20/55-day breakouts, 2N stop, add every half N up to 4 units, 10/20-day exits",
                 "Donchian / Turtle breakout", "Duplicate", "duplicate", {}, "Donchian breakout family tested in earlier rounds; the video's own minute-checked test loses heavily"),
 "VnYanEk2PWs": ("Scalping", "87.7% win rate (title only)", "1-min: MACD cross below zero above EMA200 (mirror), swing stop, 1.5R",
                 "MACD + 200 EMA", "Duplicate", "duplicate", {}, "MACD + 200 EMA family already tested (fails); title says stochastic but the video uses MACD"),
 "O8D7K01Px0w": ("Day trading", "Own test: 185 trades, 41% win, -4.5% (PF 0.97)", "EURUSD H1: MACD cross below zero above EMA200, stop beyond EMA200, 1.5R",
                 "MACD + 200 EMA", "Duplicate", "duplicate", {}, "Same family already tested; the video's own honest test also loses"),
 "fB9KSZC4XdM": ("Day trading", "About 3 trades a week (no results)", "30-min crypto: sweep of a 5/5 swing point, close back inside, RSI on the right side of 50, stop at the swing, 1.5R",
                 "False-breakout fade (swing failure)", "Duplicate", "duplicate", {}, "Same family as Turtle Soup and the Wyckoff spring (both fail); adds only an RSI-50 check"),
 "sUcvpDSsQz0": ("Swing", "+62% in a year on BTC, 30 trades, PF 2.6", "Close beyond the 20-bar high/low, stop 2.5 ATR, target 2R",
                 "Donchian breakout", "Duplicate", "duplicate", {}, "Donchian breakout family tested in earlier rounds; audio partly garbled"),
 "j9M7XcruwoQ": ("Investing", "70/15/15 equity/debt/gold beat 70/30 by ~1-2%/yr over 25 years (India)", "Static equity/debt/gold mixes, yearly rebalance if off by 5 points", None,
                 "Not testable", "not_testable", {}, "Needs Indian equity, debt and gold series in rupees"),
 "CFZUA0-JEbQ": ("Investing", "Stars & Stripes (50 India / 50 US) ~16%/yr but ~60% drop; Textbook 50/20/10/20 picked as best", "Static mixes of Indian equity, debt, gold and US equity", None,
                 "Not testable", "not_testable", {}, "Needs Indian debt and rupee series; static-weight idea already covered by 90/10 and All-Weather"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b8"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 8",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 8", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
