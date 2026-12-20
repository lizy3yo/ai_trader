"""Write hunt batch 6 verdicts: tracker documents (results/yt_hunt/seed_b6/<id>.json) + registry statuses.

  python tools/yt_batch6_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 6 verdicts (results/yt_hunt/batch6_results.txt)
 "3oNAwWjmuuo": ("Swing", "3,856% in 6 years on 8 coins (buy-and-hold 1,099%)", "4h: close crosses the rolling VWAP, MACD crossed its signal within 5 bars, histogram rising, RSI > 50, volume above average, close above EMA200 (mirror short); exit after 2 closes back past VWAP, 3 ATR stop",
                 "VWAP + MACD momentum breakout", "Fail", "tested", {"avgR": 3.032, "t": 1.5, "win": 23, "mkts": "2/2", "trades": 74},
                 "BTC+ETH H4: big average (+3.0R) from only 74 trades, almost all of it in the first half (+5.9R vs +0.16R), t 1.5. Faster VWAP (50): t 2.2. 11 markets: break even"),
 "jI7A8xF14Wg": ("Scalping", "+35% in 24 days, 49% win rate at 1.5R (150 trades)", "Gold 1-min: EMA50 above EMA200, a close back above EMA50 after a dip below it -> buy; stop under the dip low, target 1.5R (mirror short); skip Asia",
                 "EMA 50/200 pullback (1-minute)", "Fail", "tested", {"avgR": -0.203, "t": -7.2, "win": 32, "mkts": "0/1", "trades": 1690},
                 "Gold M1 (Jul-Nov 2026): -0.20R per trade, 32% win; skipping Asia or moving the stop to entry changes nothing; loses on every market on M1 and M5 after spread"),
 "jSv-rx8qEv0": ("Swing", "92% win rate claimed; 80% win on 3 years of EURUSD", "Daily Bollinger(20,2): close above the upper band -> sell, close below the lower -> buy; no stop, exit (and reverse) at the other band",
                 "Bollinger band-to-band reversal, no stop", "Fail", "tested", {"avgR": -0.494, "t": -3.2, "win": 60, "mkts": "4/11", "trades": 1571},
                 "60% of trades win but the losers run: -0.49 ATR per trade on 11 markets (EURUSD -0.92). With a 2 ATR stop: -0.16R. The video's own 10-year run also collapsed"),
 "FHbJi8Qg-js": ("Day trading", "34% a year on SPY hourly, 27%/yr with 6% drawdown at a 2 ATR stop", "1h: close below Bollinger(30,2) and RSI(13) < 30 -> buy next open; target the middle band, stop 1 or 2 ATR",
                 "Bollinger + RSI oversold reversal (intraday index)", "Fail", "tested", {"avgR": -0.062, "t": -1.4, "win": 34, "mkts": "0/1", "trades": 933},
                 "US500 H1 with the video's final 2 ATR stop: -0.06R per trade; 1 ATR stop -0.03R; US100 and all 11 markets lose too"),
 "d69TULTp3FQ": ("Day trading", "63% win rate, Sharpe 4.2 on WTI crude (1.5 years)", "Renko bricks: z-score (20) crosses its 20-period average -> enter, exit on the cross back; stop at the turning point; optional bigger-brick trend filter",
                 "Renko z-score mean reversion", "Fail", "tested", {"avgR": -0.087, "t": -2.7, "win": 28, "mkts": "0/1", "trades": 2175},
                 "Oil M5 Renko 2025-26 with real spread: $0.15 bricks -0.09R per trade, smaller bricks worse (-0.15, -0.27R), the dual-brick filter -0.16R; 11 markets lose"),
 "2kdAJwZOPAI": ("Investing", "Nifty 50: same return (11.8% vs 11.5%/yr) with drops cut from 60% to 40%", "Every 15 trading days: hold the index while its rate of change is positive, else cash",
                 "Index trend timing (rate of change > 0)", "Fail", "tested", {},
                 "SPY 2000-2026: cuts the worst drop (-55% to -28..-34%) but gives up 1.3-2.4%/yr (2.6-2.9%/yr even with cash earning short Treasuries); 0 of 3 lookbacks pass on SPY; scattered single passes on QQQ and EFA"),
 "TluzSLsLu8o": ("Scalping", "260% with 10x leverage on BTC 5-min", "SuperTrend(55, 2) flip with a matching candle, optional EMA200, 0.5% stop, 3% target",
                 "SuperTrend flip", "Duplicate", "duplicate", {}, "SuperTrend family already tested (fails); the fixed 0.5%/3% exit is only an exit tweak"),
 "DnzPL25weS4": ("Day trading", "38R in 100 trades on US30", "Not stated: a Hindi live stream, the setup is only drawn on charts", None,
                 "Not testable", "not_testable", {}, "No rule is spoken; mostly psychology talk"),
 "3sIrL84tNGw": ("Swing", "42% in 6 months, Sharpe over 2 (Nifty 500 stocks)", "Price velocity / acceleration / price-volume derivative + SMA20 above SMA200, 2 ATR stop, 3 ATR trail", None,
                 "Not testable", "not_testable", {}, "The derivative thresholds are only in a paid document; Indian single stocks"),
 "L--D0On9a2w": ("Swing", "High win rate (concept)", "Mean reversion around a 20-day EMA (concept only)", None,
                 "Not testable", "not_testable", {}, "Introduction to mean reversion; no rules"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b6"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 6",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 6", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
