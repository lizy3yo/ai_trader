"""Write hunt batch 4 verdicts: tracker documents (results/yt_hunt/seed_b4/<id>.json) + registry statuses.

  python tools/yt_batch3_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 4 verdicts (results/yt_hunt/batch4_results.txt + batch4_robust.txt)
 "85aAcgxpiJU": ("Swing", "107%/yr on 8 cryptos (8h), max drop 9.5%", "Long only: close breaks above Bollinger(40, 2.5) upper band while above EMA200; exit when EMA55 Force Index crosses below 0; 2 ATR backup stop",
                 "Bollinger breakout + Force Index exit (crypto trend)", "Pass", "tested", {"avgR": 1.468, "t": 4.8, "win": 42, "mkts": "2/2", "trades": 243, "best_session": "London 03-08 (+2.085)"},
                 "BTC+ETH H4 2013-2026 after XM costs and swaps: +1.47R per trade, t 4.8, both coins and both halves positive; passes with stop 1.5/3 ATR, no EMA filter, a bar-late fill, spread x2 and on 8h; beats 100% of 200 random long entries (+0.58R). Only crypto: 11-market H4 t 2.7. 55% of profit from the 10 best trades; BTC needs ~$560 at 2% risk (ETH $46)"),
 "AODLb0npbeM": ("Day trading", "19.6%/yr after costs on SPY 2007-2024 (Zarattini paper)", "Intraday noise-area breakout: band = open x (1 +- 14-day average move by time of day); enter on a 30-min close outside it, VWAP trailing exit, flat at 16:00",
                 "Noise-area intraday breakout (Zarattini)", "Watch", "tested", {"t": 3.0, "mkts": "1/2", "trades": 1894},
                 "Nasdaq (US100) works: +9.3%/yr unlevered, worst drop -9%, 8 of 9 years up, t 3.0. S&P 500 (the paper's market) is flat on XM data (t 0.5) and loses with double spread; Nasdaq drops to t 1.7 with double spread. Watch list, Nasdaq only"),
 "rNo5mcuoCaM": ("Investing", "23% CAGR on Indian ETFs", "Monthly: score = 1-month + 2-month return, hold the top 2 (or 5) equal weight, sell when rank falls below 4 (8)",
                 "ETF momentum rotation (1m + 2m score)", "Fail", "tested", {},
                 "US analog (13 ETFs) 2004-2026: top 5 beats SPY on risk (11.2%/yr, drop -33% vs -55%) but since 2015 it is no better than simply holding all 13 equally (Sharpe 0.83 vs 0.84) and trails SPY; top 2 (video's main) loses to SPY"),
 "OSxKaVSvHM4": ("Investing", "20.5%/yr, -39.7% drop", "1/3 TQQQ, 1/3 gold, 1/3 T-bills; monthly, move the excess into T-bills when a third is above 130% of target, top up below 70%",
                 "Leveraged ETF band rebalance (TQQQ/GLD/BIL)", "Fail", "tested", {},
                 "Reproduces roughly (18.2%/yr 2010-2026) but worst drop -42% vs SPY -34% and Sharpe 0.93 vs 0.95; QQQ alone did the same 18.1% with -35%; plain yearly rebalance of the thirds did better (19.7%, -32%)"),
 "tv-p66mHftQ": ("Day trading", "+27.5% after 200 trades, PF 1.3", "Hull Suite (9) colour flip + SMMA100 + SMA800 + CMO(200) above its EMA20; stop 2 ATR(50); half at 1R, stop to entry, rest at 2R",
                 "Hull MA + Chande momentum filter", "Fail", "tested", {"avgR": -0.211, "t": -31.6, "win": 40, "mkts": "0/11", "trades": 24325},
                 "S&P 500 15-min 2022-2026: -0.08R per trade; all 11 markets lose"),
 "Q30QN8dL6fg": ("Scalping", "+5,600% optimized on ETH 5-min", "EMA5>21 and EMA50>200, %B > 0.75, ADX > 15, Awesome Oscillator > 2; fixed % take profit / stop",
                 "EMA stack + %B + ADX + AO", "Fail", "tested", {"avgR": -0.09, "t": -5.2, "win": 61, "mkts": "0/2", "trades": 1816},
                 "ETH+BTC 5- and 15-min: original 1%/2% exits lose (61% wins, -0.09R); the in-sample 'optimized' exits break even at best"),
 "hPWDYDSbIAw": ("Scalping", "99% win rate (re-tested: 55%)", "UT Bot (2, 6) signal + Schaff Trend Cycle at an extreme and turning; stop at the 10-bar swing, 1.5R",
                 "UT Bot + STC scalp", "Fail", "tested", {"avgR": -0.289, "t": -29.5, "win": 29, "mkts": "0/12", "trades": 13747},
                 "ETH 5-min -0.29R per trade, 29% wins; loses on all 12 markets"),
 "Mle-qw4PqAs": ("Swing", "Crypto hit-and-run vs trend following", "2h 20-bar breakout, +-4% exit vs trailing stop",
                 "Donchian / channel breakout family", "Duplicate", "duplicate", {}, "Breakout family already tested; the video's own test loses after costs"),
 "UlJse8pxyEs": ("Investing", "Buy the dip beats DCA?", "No rules given", None, "Not testable", "not_testable", {}, "No mechanical rules in the video"),
 "3cv505nvftw": ("Investing", "4% rule failed for 1966 retirees", "Retirement withdrawal study (4% of start, inflation-adjusted, 60/40)", None,
                 "Not testable", "not_testable", {}, "A withdrawal study, not a trading rule. Useful facts: 3.5% never failed since 1871; a 1% yearly fee raised failures from 5 to 18 start years"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b4"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 4",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 4", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
