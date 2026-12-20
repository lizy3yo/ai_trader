"""Write hunt batch 16 verdicts: tracker documents (results/yt_hunt/seed_b16/<id>.json) + registry statuses.

  python tools/yt_batch16_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 16 verdicts (results/yt_hunt/batch16_results.txt)
 "pmiSf7txM60": ("Swing", "20 of 22 weekly SFPs led to a 10%+ move (91%), BTC 2021-26 counted by hand", "Weekly candle sweeps the last swing high/low and closes back inside -> enter against it, stop beyond the wick",
                 "Swing failure pattern (weekly)", "Fail", "tested", {"avgR": 0.115, "t": 0.3, "win": 25, "mkts": "1/1", "trades": 40},
                 "Coded mechanically on all BTC weekly history: only 21 of 58 SFPs (36%) reached a 10% move before the stop; as a trade +0.12R, t 0.3; 11 markets t 0.8 with a losing second half"),
 "JrdEQwOhCA0": ("Swing", "~500 trades on USDJPY 4h, 54% win at 1:1", "After a strong candle, limit order at its 50% retracement in the same direction, stop beyond the candle, 1-1.2R",
                 "50% candle retracement entry", "Fail", "tested", {"avgR": -0.188, "t": -3.8, "win": 42, "mkts": "0/1", "trades": 414},
                 "USDJPY H4 -0.19R per trade at 1R (42% win), -0.15R at 1.2R; tighter 0.75 stop with 2R -0.24R; all 11 markets lose"),
 "o48kLYJqLyA": ("Swing", "Own 45-year test of Qullamaggie's episodic pivots: 2.6%/yr vs 11.6% buy-and-hold; negative in the 2020s", "Stock gaps 10%+ on 3x volume to a 60-day high, drifts 2-15 days, buy the break; partial exits, 4-day-low trail", None,
                 "Not testable", "not_testable", {}, "Needs the whole US stock market with volume and delisted names; the video's own careful test finds the edge weak"),
 "5KHVU0zOmks": ("Day trading", "No backtest numbers despite the title", "Daily trend + 1-min break and retest of pre-market / first 5-min levels, 2R",
                 "Break and retest / first candle", "Duplicate", "duplicate", {}, "Discretionary; families already tested (fail)"),
 "-sOY7gZN1DM": ("Swing", "Own test: all 4 dip rules lose on 9 coins 2021-26 (best -4.9%/yr after costs)", "Buy crypto after a >5% day, RSI(2) < 10, a 20-day low or 3 red days; 10% stop, 5-10 day exit",
                 "Crypto dip-buying", "Duplicate", "duplicate", {}, "Dip-buying family; the video's own honest test agrees it fails on crypto"),
 "2ZXq8lPX7ns": ("Day trading", "BTC 1h 2026: +30%, 435 trades, 37% win (1.5 ATR); 1.75 ATR turns negative", "Candle range >= 1.5 ATR -> enter in its direction, 1 ATR stop, 2 ATR target",
                 "Big-candle momentum", "Duplicate", "duplicate", {}, "1.5-ATR candle momentum failed in an earlier hunt batch; the video's own variant flips negative"),
 "2NI44nAh3co": ("Day trading", "62% win at 1.5R in 100 BTC trades", "MACD cross below zero above the 200 MA (mirror), swing stop, 1.5R",
                 "MACD + 200 EMA", "Duplicate", "duplicate", {}, "MACD + 200 EMA family already tested (fails)"),
 "o5hzNb7TUgY": ("Day trading", "Own 100 trades on BTC 15-min: -10%", "Rob Hoffman inventory retracement bar failure in the trend of his moving-average overlay, 1.5R", None,
                 "Not testable", "not_testable", {}, "Overlay averages not defined; the video's own test loses"),
 "wRGE5V3OB7o": ("Day trading", "Large caps 10 years: ~+4-6% total, PF ~1 (vs '$583 -> $1M')", "Gap up 2%+, relative volume 2x, green candle -> buy the close, 3% stop, 5% target", None,
                 "Not testable", "not_testable", {}, "Needs small caps with volume data; the video's own large-cap test is about break-even"),
 "Uru3vAxoHUA": ("Swing", "Own test: did worse than random buying in both rising and falling markets", "Breakout buying (exact rule not stated)", None,
                 "Not testable", "not_testable", {}, "Rule not stated; the creator's own test loses to random entries"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b16"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 16",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 16", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
