"""Rank registry videos by how likely the title holds a testable strategy (cheap, title-only), so batches
start with the most promising. Popularity is NOT used in the score. Near-duplicate titles are grouped.

  python tools/yt_triage.py [--top 80]      -> results/yt_hunt/triage.csv + printout
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

POS = {r"backtest": 3, r"tested": 3, r"\btest(ed|ing)?\b": 1, r"\brules?\b": 2, r"strategy": 2, r"system": 1,
       r"win ?rate": 1, r"\d+ ?(trades|times|years)": 2, r"\d+%": 1, r"profit factor|drawdown|sharpe": 2,
       r"mean reversion|momentum|trend following|breakout|pullback": 1, r"portfolio|allocation|dca|dollar cost": 1,
       r"quant|systematic|algorithmic|mechanical": 2, r"rsi|macd|bollinger|ema|sma|vwap|atr|supertrend|donchian": 1}
NEG = {r"\blive\b|stream": -4, r"news|update|today|tomorrow|this week": -3, r"prediction|price target|will (go|hit)": -4,
       r"signal(s)? group|copy trad|bot (for sale|download)|giveaway|discord|course review": -3,
       r"#shorts|shorts\b": -5, r"motivation|mindset|psychology|lifestyle|day in the life": -3,
       r"crash|collapse|warning|urgent|breaking": -3, r"how to (open|use) (an )?account|tutorial for beginners": -2,
       r"hindi|urdu|tamil|bangla|español|português|bahasa": -5}
STYLE = [("Scalping", r"scalp|1 ?min|5 ?min|tick"), ("Day trading", r"day trad|intraday|opening range|orb\b|vwap|silver bullet|first candle|london|new york"),
         ("Investing", r"invest|portfolio|dividend|dca|dollar cost|index fund|etf|retire|buffett|allocation"),
         ("Trend", r"trend follow|turtle|donchian|momentum|200 day|moving average cross|cta|time series"),
         ("Swing", r"swing|daily|4 ?h|weekly|pullback|mean reversion|rsi ?2|connors")]


def norm(t: str) -> str:
    t = re.sub(r"[^a-z0-9 ]", " ", t.lower())
    stop = {"the", "a", "i", "this", "that", "to", "for", "and", "of", "in", "my", "you", "it", "is", "with", "on", "how"}
    return " ".join(w for w in t.split() if w not in stop)


def score(title: str) -> int:
    t = title.lower()
    s = sum(v for k, v in POS.items() if re.search(k, t))
    s += sum(v for k, v in NEG.items() if re.search(k, t))
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=80)
    a = ap.parse_args()
    reg = H.load_reg()
    rows, seen = [], {}
    for r in reg.values():
        if r["status"] != "new":
            continue
        sc = score(r["title"])
        key = " ".join(sorted(set(norm(r["title"]).split()))[:12])
        dup = seen.get(key)
        seen.setdefault(key, r["id"])
        st = next((n for n, p in STYLE if re.search(p, r["title"].lower())), "Other")
        rows.append({"id": r["id"], "score": sc, "style": st, "dup_of": dup or "", "views": r.get("views", ""),
                     "channel": r["channel"], "title": r["title"]})
    rows.sort(key=lambda x: (-x["score"], x["title"]))
    out = ROOT / "results/yt_hunt/triage.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(f"{len(rows)} new videos scored; score >= 5: {sum(r['score'] >= 5 for r in rows)}; "
          f"near-duplicate titles: {sum(1 for r in rows if r['dup_of'])}")
    print("by style (score >= 5):", dict(Counter(r["style"] for r in rows if r["score"] >= 5)))
    for r in rows[:a.top]:
        if r["dup_of"]:
            continue
        print(f"{r['score']:3d} {r['style']:11s} {str(r['views'])[:9]:>9s} {r['id']} | {r['channel'][:22]:22s} | {r['title'][:85]}")


if __name__ == "__main__":
    main()
