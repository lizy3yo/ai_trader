"""Write hunt batch 10 verdicts: tracker documents (results/yt_hunt/seed_b10/<id>.json) + registry statuses.

  python tools/yt_batch10_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 10 verdicts (results/yt_hunt/batch10_results.txt)
 "0y8yBvqJyXU": ("Day trading", "Original rules: 946 trades, 54% win, PF 1.29 on NQ 2021-26 (viral version PF 1.02)", "Regular hours: stop orders at today's open +- 0.5 x yesterday's range, first trigger only, stop at the other level, out at the close",
                 "Larry Williams volatility breakout", "Fail", "tested", {"avgR": 0.063, "t": 2.7, "win": 54, "mkts": "1/1", "trades": 795},
                 "Closest miss of batch 10: US100 M15 2022-26 +0.06R per trade, t 2.7, every year positive, any k 0.4-0.7. But on the longer hourly history 2016-2022 it is flat (t 0.7), S&P weaker, other markets lose. The viral version (Donchian touch + LWTI) is a duplicate"),
 "TBhv2tofPI8": ("Swing", "MSFT 10 years: +49% vs buy-and-hold +715%", "Close above Keltner (EMA20 + 2 ATR) -> buy; exit on a 2 ATR trailing stop",
                 "Keltner channel breakout", "Fail", "tested", {"avgR": 0.129, "t": 2.4, "win": 39, "mkts": "5/11", "trades": 853},
                 "11 markets daily longs +0.13R per trade but t 2.4, only 5 of 11 markets positive, fading second half; long + short break even"),
 "Ug3TYTSqaM4": ("Swing", "Profit factor 1.5 (no other numbers)", "Daily inside bar whose candle is mostly wick -> stop orders at its high and low for the day, stop at the other side, 1R (or 5R)",
                 "Inside bar breakout", "Fail", "tested", {"avgR": -0.055, "t": -3.2, "win": 48, "mkts": "4/11", "trades": 3456},
                 "Replayed hour by hour: -0.06R per trade at 1R, -0.12R at 5R"),
 "Ga77R3jFL4E": ("Swing", "96 wins out of 100, +119% (EURUSD H4)", "Above EMA200, MFI oversold, first green Heikin Ashi candle -> buy; 5 ATR stop, 0.25R target",
                 "Heikin Ashi + MFI", "Fail", "tested", {"avgR": -0.162, "t": -1.6, "win": 68, "mkts": "0/1", "trades": 34},
                 "EURUSD H4 wins 68% but each loss wipes four wins: -0.16R per trade; 11 markets win 78% and still lose"),
 "uSkGE0ujyn4": ("Day trading", "Own test: 36% win at 1.5R, losing", "RSI crosses above 70 above EMA200 with ADX > 25 -> buy; stop at EMA21, 1.5R (mirror)",
                 "RSI momentum + ADX", "Fail", "tested", {"avgR": -0.079, "t": -6.7, "win": 38, "mkts": "1/11", "trades": 10554},
                 "11 markets H1 -0.08R per trade, M15 -0.17R; matches the video's own losing result"),
 "WxpYH4CmQ1U": ("Day trading", "52% win in hand-picked good markets, 34% in bad (1.5R)", "Gold 30-min: Parabolic SAR flips below price, Alligator aligned, above the 200 MA, stop at the SAR, 1.5R",
                 "Parabolic SAR + Alligator", "Fail", "tested", {"avgR": -0.027, "t": -0.7, "win": 39, "mkts": "0/1", "trades": 1157},
                 "Gold M30 -0.03R per trade (the video's 'good market' split was picked by eye); 11 markets -0.16R"),
 "CHZjILOv_Mo": ("Swing", "Price went up next day 54 times out of 100", "Daily bullish engulfing above the 200 MA -> expect a move up the next day",
                 "Bullish engulfing candle", "Fail", "tested", {"avgR": -0.02, "t": -1.6, "win": 49, "mkts": "3/11", "trades": 2872},
                 "Next day up only 49% on 11 markets; SPY next day -0.12% on average (44% up); no edge"),
 "HxlmHHwKB8w": ("Swing", "Textbook version turned $10k into $255; tuned version 'held up' (no numbers)", "Stochastic 55 deep oversold cross at a real support (mirror at resistance), stop beyond the swing by 2 ATR, 1.5R",
                 "Stochastic reversal at support/resistance", "Fail", "tested", {"avgR": -0.109, "t": -2.0, "win": 39, "mkts": "1/7", "trades": 509},
                 "7 FX daily -0.11R per trade with a support/resistance stand-in (levels are drawn by eye in the video), H4 -0.09R; no better without the level filter"),
 "dQh-WXMI0SE": ("Scalping", "62-82% win rate in 100-trade samples (under a month)", "5-min: candle clear of all three Alligator lines + engulfing -> enter; stop beyond the lines, 1R",
                 "Alligator + engulfing scalp", "Fail", "tested", {"avgR": -0.353, "t": -14.3, "win": 33, "mkts": "0/1", "trades": 1468},
                 "EURUSD M5 wins 33%, -0.35R per trade (M1 -0.65R); all 11 markets lose"),
 "MaDNoHplj2U": ("Day trading", "+276%, 63% win on AVAX 1h (optimised)", "CCI(110) above +80, CCI(5) dips below -100 and crosses back up -> buy; ATR stop, 2R",
                 "Trend filter + oscillator pullback", "Duplicate", "duplicate", {}, "Same family as the RSI and Williams %R pullbacks already tested (fail); parameters optimised on one coin"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b10"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 10",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 10", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
