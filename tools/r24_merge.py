"""Merge the round-24 part runs (per market, last six videos, ATR stop) into results/video_r24/summary.txt and
list every rule x chart against the pass mark (t >= 3, beats the coin, most markets positive, both halves).

  python tools/r24_merge.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402
import tools.video_r24_test as V          # noqa: E402

OUT = ROOT / "results/video_r24"


def main():
    parts = [p for p in OUT.glob("trades_*.csv") if p.name != "trades.csv"]
    df = pd.concat([pd.read_csv(p, parse_dates=["ny"]) for p in parts], ignore_index=True)
    df = df.drop_duplicates(subset=["rule", "tf", "market", "ny", "dir", "R"])
    df.to_csv(OUT / "trades.csv", index=False)
    txt = V.summarize(df, "ROUND 24 - 30 Trading Lab videos, exact rules (A = video exits, B = usual exits: 1.5 ATR stop, 2R,"
                          " EMA200 direction).\nReal spread + swap, stop-first, exits at the next open after a close signal."
                          "\nRules: results/R24_PROTOCOL.md. Extra (MACD claims, Buffett, Finviz, BNF/Kullamagi stocks):"
                          " extra.txt\n")
    s3 = df[df.rule.str.startswith("03")]
    if len(s3):
        t = s3.groupby(["rule", "tf"]).agg(trades=("R", "size"), stopped=("stop_hit", "mean"), avgR=("R", "mean"))
        txt += "\n03 stop-out rate and result on identical entries:\n" + t.round(3).to_string() + "\n"
    rows = []
    for (rule, tf), g in df.groupby(["rule", "tf"]):
        for lab, col in (("A", "R"), ("B", "R_usual")):
            gg = g[np.isfinite(g[col])]
            n, mu, tt, w = E.stats(gg[col].to_numpy(float))
            if n < 30:
                continue
            mp = gg.groupby("market")[col].mean()
            half = gg.sort_values("ny")[col].to_numpy()
            ok = (tt >= 3 and mu > g.coin.mean() + 0.02 and (mp > 0).mean() > 0.5
                  and half[:len(half) // 2].mean() > 0 and half[len(half) // 2:].mean() > 0)
            rows.append((rule[:60], tf, lab, n, mu, tt, int((mp > 0).sum()), len(mp), ok))
    P = pd.DataFrame(rows, columns=["rule", "tf", "exits", "trades", "avgR", "t", "mkts_pos", "mkts", "PASS"])
    txt += ("\nPASS CHECK (t >= 3, beats coin by 0.02R, > half of markets positive, both halves positive):\n"
            f"{int(P.PASS.sum())} of {len(P)} rule/chart/exit combinations pass.\n")
    txt += "Top 15 by luck score:\n" + P.sort_values("t", ascending=False).head(15).round(3).to_string(index=False) + "\n"
    txt += f"\nPositive average in {int((P.avgR > 0).sum())} of {len(P)} combinations.\n"
    (OUT / "summary.txt").write_text(txt, encoding="utf-8")
    print(txt[-4000:])


if __name__ == "__main__":
    main()
