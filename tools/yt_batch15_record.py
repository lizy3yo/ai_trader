"""Write hunt batch 15 verdicts: tracker documents (results/yt_hunt/seed_b15/<id>.json) + registry statuses.

  python tools/yt_batch15_record.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

V = {  # batch 15 verdicts (results/yt_hunt/batch15_results.txt)
 "zLpzTberr2w": ("Swing", "BTC 2h: 274 trades, +324%, PF 2; works on many markets", "Three green candles in a row, each bigger than the last -> buy; exit when squeeze momentum turns red; 10 ATR stop",
                 "Three-bar expanding momentum", "Fail", "tested", {"avgR": 0.47, "t": 2.2, "win": 42, "mkts": "1/1", "trades": 542},
                 "BTC 2h +0.47 ATR per trade, t 2.2, fading second half; 4h t 2.1 (second half flat); filter version t 1.4; 11 markets H4 lose, D1 t 1.8"),
 "ZfCK82BV2ZY": ("Day trading", "Own test of the original rule: -65% over 10 years on BTC 1h", "Price > EMA8 > EMA14 > EMA50 and StochRSI crosses up above 50 -> buy; 3 ATR stop, 2 ATR target (mirror)",
                 "StochRSI + EMA stack", "Fail", "tested", {"avgR": -0.149, "t": -7.3, "win": 52, "mkts": "0/1", "trades": 1735},
                 "BTC H1 -0.15R per trade (matches the video's own -65%); all 11 markets lose"),
 "ITPzA3OUtRM": ("Investing", "Lump sum $1.195M > DCA $1.157M > buy-the-dip $1.123M ($6k/yr, SPY 1996-2025)", "Monthly DCA vs saving cash and buying 10% dips vs investing each January",
                 "DCA vs buy the dip vs lump sum", "Duplicate", "duplicate", {},
                 "Reproduced: DCA $1,156k and lump sum $1,195k match the video; the dip buyer is about level with DCA at a 10% trigger (5%: +$36k; 15-20%: -$73k to -$102k). Investing each January (lump sum) wins - same lesson as earlier DCA tests"),
 "B82zrq-L30g": ("Investing", "7.15%/yr vs SPY 7.7%, 66% drawdown (US stocks 2000-2025)", "Every January and July buy the 30 stocks with the best 12-1 month return, equal weight",
                 "12-month stock momentum", "Fail", "tested", {"cagr": 23.8, "dd": -65, "sharpe": 0.95},
                 "On today's S&P 500 stocks: 23.8%/yr but a -65% drop and Sharpe 0.95 vs holding the same stocks equally 18.1%/yr, -52%, 1.12 -> worse on risk (and flattered by survivorship)"),
 "t_YcVKvs4jo": ("Investing", "Lump sum beats weekly DCA from most start dates; DCA wins from cycle peaks", "$10k lump sum vs weekly DCA into Bitcoin", None,
                 "Duplicate", "duplicate", {}, "No trading rule; DCA comparisons already covered"),
 "fMMAHumlw7U": ("Swing", "30 popular strategies: 6 work, 6 borderline, 18 fail (winning rules behind a link)", "Re-tests of popular strategies; S&P 3 down closes -> buy, sell on the first up close (91 trades, PF 3.83)",
                 "Strategy round-up", "Duplicate", "duplicate", {}, "Its fully stated winner is the S&P dip-buying family we already trade; the rest repeat tested families and mostly fail, as here"),
 "E0ttXxFqGkQ": ("Scalping", "~60% win, similar to buy-and-hold (optimised)", "BTC 5-min: EMA5 crosses EMA9 with EMA/RSI filters, 10% stop, 80% target",
                 "EMA cross", "Duplicate", "duplicate", {}, "EMA-cross family; settings picked by optimisation"),
 "sD2P25HZ93o": ("Swing", "BTC: 24%/yr, Sharpe 0.71, -54% drop (no costs)", "Long/short by distance from an SMA (rule in an earlier video)", None,
                 "Not testable", "not_testable", {}, "The rule itself is not in this video"),
 "ZGzyS98NR4A": ("Swing", "Own 3-year test: profitable before fees, loses after", "Long perp where funding is cheap, short where it is expensive; rebalance weekly", None,
                 "Not testable", "not_testable", {}, "Needs cross-exchange funding data; the video's own test loses after fees"),
 "JptPekWx-1M": ("Swing", "4-6% total vs much more for buy-and-hold (author: bad strategy)", "XGBoost on technical, options-volume and macro features predicting tomorrow's S&P return", None,
                 "Not testable", "not_testable", {}, "Needs CBOE options volume data; the author's own result trails buy-and-hold"),
}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_b15"
    out.mkdir(parents=True, exist_ok=True)
    for vid, (style, claim, rule, fam, verdict, status, res, note) in V.items():
        r = reg[vid]
        doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
               "views": int(float(r["views"])) if r.get("views") else None,
               "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
               "style": style, "claim": claim, "rule": rule, "family": fam, "verdict": verdict, "round": "Hunt 15",
               "note": note, **res}
        doc = {k: v for k, v in doc.items() if v not in (None, "")}
        (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        r.update(status=status, verdict=verdict, family=fam or "", round="Hunt 15", note=note[:200])
    H.save_reg(reg)
    print(len(V), "records written")


if __name__ == "__main__":
    main()
