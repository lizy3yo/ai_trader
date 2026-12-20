"""Round 64: one crypto second-leg bot spread over 30m / 1h / 2h / 4h bars (quarter risk each) vs each single version.

Plan (written before any result): results/ROUND64_PLAN.md
    python tools/round64.py     -> results/round64/results.txt
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/round64"
SYMS = ["BTCUSD", "ETHUSD"]
PERS = {"BUILD": ("2017-01-01", "2023-01-01", 72), "CHECK": ("2023-01-01", "2025-01-01", 24), "EXAM": ("2025-01-01", "2026-12-01", 23)}
VERS = ("30m", "1h", "2h", "4h")
USD = 33.0


def load(tag, v):
    rows = []
    for s in SYMS:
        if v in ("30m", "1h"):
            tr = pickle.load(open(ROOT / f"results/round53/{tag}/sl_{s}.pkl", "rb"))["res"]["SECOND-30M" if v == "30m" else "SECOND-1H"]
        else:
            tr = pickle.load(open(ROOT / f"results/round51/{tag}/trades.pkl", "rb"))[s]["res"][2 if v == "2h" else 4]
        rows += [(pd.Timestamp(x[4]), x[3]) for x in tr]          # booked at exit
    return pd.DataFrame(rows, columns=["exit", "R"]).sort_values("exit")


def stats(df, w, a, b, nmon):
    q = df[(df.exit >= a) & (df.exit < b)]
    usd = q.R.to_numpy() * USD * w
    c = np.cumsum(usd)
    dd = float((c - np.maximum.accumulate(np.r_[0.0, c])[1:]).min()) if len(c) else 0.0
    mo = pd.Series(usd, index=q.exit.dt.to_period("M")).groupby(level=0).sum()
    mo = mo.reindex(pd.period_range(a, pd.Timestamp(b) - pd.Timedelta(days=1), freq="M"), fill_value=0.0)
    return usd.sum() / nmon, dd, mo.mean() / mo.std() if mo.std() > 0 else np.nan


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["Round 64: crypto second leg spread over 4 bar sizes (plan: results/ROUND64_PLAN.md). Today's XM costs; single versions at $33 "
         "a trade, ENSEMBLE at $8.25 a trade in each of the 4.", ""]
    ok_all = True
    for tag in ("today", "today_x1.5"):
        D = {v: load(tag, v) for v in VERS}
        ens = pd.concat(list(D.values())).sort_values("exit")
        L.append(f"[{tag}]")
        for p, (a, b, nm) in PERS.items():
            e_usd, e_dd, e_sh = stats(ens, 0.25, a, b, nm)
            line, best, ok_sh = [], -np.inf, True
            for v in VERS:
                u, d, sh = stats(D[v], 1.0, a, b, nm)
                scaled = e_usd * (d / e_dd) if e_dd < 0 else np.inf
                line.append(f"{v} ${u:+.0f}/mo drop ${d:,.0f} Sharpe {sh:.2f} (ENSEMBLE at that drop ${scaled:+.0f})")
                if u > best:
                    best, best_scaled = u, scaled
                ok_sh = ok_sh and e_sh >= sh
            ok = best_scaled >= best and (ok_sh or tag != "today")
            if p != "BUILD":
                ok_all = ok_all and ok
            L.append(f"   {p}: ENSEMBLE ${e_usd:+.0f}/mo drop ${e_dd:,.0f} monthly Sharpe {e_sh:.2f} | " + " | ".join(line)
                     + f" -> {'ok' if ok else 'no'}")
        L.append("")
    L.append(f"Gate (2023-24 and 2025-26, today + 1.5x spread): {'PASS' if ok_all else 'fail'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
