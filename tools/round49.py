"""Round 49: crypto Keltner (4h, long) entries confirmed by the other coin being above its own EMA24 (4h).

Plan (written before any result): results/ROUND49_PLAN.md
    python tools/round49.py   -> results/round49/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round46 as R46  # noqa: E402

R31, R28 = R46.R31, R46.R28
OUT = ROOT / "results/round49"
PER = R28.PER
OTHER = {"BTCUSD": "ETHUSD", "ETHUSD": "BTCUSD"}
HOUR = np.timedelta64(1, "h")


def trend_table(sym):
    H = R31.load_h(sym)
    tc = H["tc"]
    k4 = (tc.astype("datetime64[h]").astype(np.int64) % 4 == 0) & ((tc - tc.astype("datetime64[h]")) == np.timedelta64(0, "ns"))
    T4, C4 = tc[k4], H["bc"][k4]
    ema = pd.Series(C4).ewm(span=24, adjust=False).mean().to_numpy()
    return T4, C4 > ema


def frame(tag):
    D = pickle.load(open(R46.OUT / tag / "trades.pkl", "rb"))
    tabs = {s: trend_table(s) for s in OTHER}
    rows = []
    for s in OTHER:
        T4, up = tabs[OTHER[s]]
        for (T, tj, d, R, tx, ratio) in D[s]["res"][4]:
            T = np.datetime64(T, "ns")
            k = int(np.searchsorted(T4, T, "right")) - 1
            ok = k >= 0 and T - T4[k] <= 4 * HOUR
            rows.append((s, T, R, bool(up[k]) if ok else np.nan))
    df = pd.DataFrame(rows, columns=["sym", "T", "R", "keep"]).sort_values("T").reset_index(drop=True)
    df["per"] = R46.R30.period(df["T"].to_numpy().astype("datetime64[ns]"))
    return df


def main():
    pst = R28.pst
    rng = np.random.default_rng(49)
    OUT.mkdir(parents=True, exist_ok=True)
    df, dx = frame("today"), frame("today_x1.5")
    L = ["Round 49: crypto Keltner entries confirmed by the other coin (plan: results/ROUND49_PLAN.md). Today's XM costs; "
         "1R = the 3-ATR stop; $ = R x $33.", ""]
    ok_all = True
    for p, (a, b) in PER.items():
        q = df[(df.per == p) & df.keep.notna()]
        k = q.keep.astype(bool).to_numpy()
        Rk, Rr = q.R.to_numpy()[k], q.R.to_numpy()[~k]
        draws = np.array([q.R.to_numpy()[rng.choice(len(q), k.sum(), replace=False)].mean() for _ in range(1000)])
        beat = float((draws < Rk.mean()).mean())
        T = q["T"].to_numpy().astype("datetime64[ns]")
        sa, sk = pst(T, q.R.to_numpy(), a, b), pst(T[k], Rk, a, b)
        scaled = sk["usd_mo"] * (sa["dd"] / sk["dd"]) if sk["dd"] < 0 else np.inf
        qx = dx[(dx.per == p) & dx.keep.notna()]
        kx = qx.keep.astype(bool).to_numpy()
        c4 = qx.R.to_numpy()[kx].mean() > qx.R.to_numpy()[~kx].mean()
        ok = Rk.mean() > Rr.mean() and beat >= 0.95 and scaled >= sa["usd_mo"] and (c4 if p == "CHECK" else True)
        if p != "BUILD":
            ok_all = ok_all and ok
        per_coin = " | ".join(f"{s}: kept {int((q.sym == s).to_numpy()[k].sum())} {q.R.to_numpy()[k & (q.sym == s).to_numpy()].mean():+.3f}R"
                              f" vs removed {q.R.to_numpy()[~k & (q.sym == s).to_numpy()].mean():+.3f}R" for s in OTHER)
        L.append(f"   {p}{' (reference)' if p == 'BUILD' else ''}: kept {k.sum()} of {len(q)} avg {Rk.mean():+.3f}R vs removed "
                 f"{Rr.mean():+.3f}R; random filters {draws.mean():+.3f}R (beat {beat:.0%}); $/month all {sa['usd_mo']:+.0f} -> "
                 f"kept {sk['usd_mo']:+.0f} (at equal drop {scaled:+.0f}); drop ${sa['dd']:,.0f} -> ${sk['dd']:,.0f}; x1.5 kept > "
                 f"removed {c4} -> {'ok' if ok else 'no'}")
        L.append(f"        {per_coin}")
    L.append("")
    L.append(f"Summary: OTHER-UP {'PASS' if ok_all else 'fail'}.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
