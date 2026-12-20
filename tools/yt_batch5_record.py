"""Write hunt batch 5 verdicts: tracker documents (results/yt_hunt/seed_b5/<id>.json) + registry statuses.

  python tools/yt_batch3_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 5 verdicts (results/yt_hunt/batch5_results.txt + batch5_robust.txt)
 "afMPvP0YBp4": ("Swing", "Profit factor 1.7 in development (US100)", "Turtle Soup: fade a false break of the 20-day (or 10-day) low/high with a stop order back inside, stop under the day's low",
                 "Turtle Soup (false breakout fade, daily)", "Fail", "tested", {"avgR": -0.271, "t": -6.5, "win": 5, "mkts": "0/11", "trades": 11203},
                 "Looked great on daily bars (+0.35R, 11/11 markets) only because a daily bar hides whether the stop was hit on the fill day. Replayed hour by hour: 75% are stopped out the same day; every version loses on all 11 markets"),
 "rIUgbCxHVB0": ("Day trading", "Decent profit factor (no numbers)", "Laguerre RSI (0.8) crosses above 0.15, close above EMA50, London hours, 120-pip stop, exit after 80 bars",
                 "Laguerre RSI pullback", "Fail", "tested", {"avgR": 0.004, "t": 0.3, "win": 49, "mkts": "6/11", "trades": 3629},
                 "AUDUSD H1 +0.03R (t 0.8); 11 markets break even; with shorts it loses"),
 "iOyz01BAGXE": ("Swing", "73% win rate in 100 trades", "SSL channel flip + close beyond Kijun-sen + Waddah Attar bar above the explosion line; half at 1 ATR, stop 1.5 ATR, rest on SSL flip",
                 "SSL + Kijun + Waddah Attar", "Fail", "tested", {"avgR": -0.052, "t": -5.9, "win": 54, "mkts": "1/11", "trades": 13391},
                 "H4 on 11 markets: -0.05R per trade; 54% reach the first target, but the rest loses more"),
 "JZXDocEovZ8": ("Day trading", "Return / drawdown 5 on USDCAD", "Connors RSI(3,2,100) below 10 for 2 bars + close below the 50-bar low, buy limit at the low, 60-pip target and stop",
                 "Connors RSI reversal (intraday FX)", "Fail", "tested", {"avgR": -0.08, "t": -4.0, "win": 47, "mkts": "1/11", "trades": 2496},
                 "USDCAD M15 -0.10R per trade; loses on 10 of 11 markets"),
 "7uZTV7GBCGM": ("Day trading", "933 trades (no results shown)", "S&P 5-min: above a rising SMA50, strong 1-hour rise, buy the first red candle; fixed stop/target; flat by the close; max 3 a day",
                 "Intraday momentum pullback (first red candle)", "Fail", "tested", {"avgR": 0.003, "t": 0.1, "win": 52, "mkts": "0/2", "trades": 294},
                 "24 versions (3 momentum levels, 2 stop sizes, 5- and 15-min, S&P and Nasdaq): small stops lose -0.4 to -0.6R; wide stops break even"),
 "WzH_T2Hbvp8": ("Investing", "$28k -> $1M+ buying TQQQ only below the 200-day", "Monthly $150 into TQQQ: A only above SMA200 (else cash), B hoard cash and buy only below SMA200, never sell",
                 "TQQQ DCA with a 200-day rule", "Fail", "tested", {},
                 "2010-2026: B ends level with plain monthly TQQQ buying (x35.7 vs x36.8) with the same -82% drop; A halves the drop (-50%) but ends with about half the money. Plain QQQ x5.7 (-34%), SPY x3.7 (-33%)"),
 "c9-SIpy3dEw": ("Day trading", "+179% on NEAR while it fell 66%", "1h close outside Bollinger(20,2) in the direction of the 4h RSI (>55 / <45), ADX > 20 (1h) and > 25 (4h), 4.5 ATR stop, exit at the opposite band",
                 "Bollinger mean reversion with higher-timeframe trend filter", "Fail", "tested", {"avgR": -0.049, "t": -1.8, "win": 57, "mkts": "0/2", "trades": 736},
                 "BTC+ETH H1 -0.05R per trade; 11 markets -0.02R; the video's 179% was mostly in-sample optimisation"),
 "pUDUzcNA0l8": ("Day trading", "0 of 12 versions profitable", "4h structure + discount zone + 15-min rejection, 3R target",
                 "Supply/demand zones + structure (SMC family)", "Duplicate", "duplicate", {}, "Tested family; the video's own backtest found no profitable version"),
 "NETFG-BtfTY": ("Swing", "41.6% CAGR on Indian ETFs", "Paid system, rules not shown", None, "Not testable", "not_testable", {}, "The rules are never disclosed"),
 "MlhX863op1Y": ("Day trading", "Higher win rate before Christmas (no numbers)", "Fade a sweep in the last 10 trading days before Christmas", None,
                 "Not testable", "not_testable", {}, "No market, setup, stop or target defined; no numbers"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b5"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 5",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 5", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
