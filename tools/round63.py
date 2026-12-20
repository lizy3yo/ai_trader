"""Round 63: cost / liquidity filters (low spread at entry, US hours) on the 30-minute crypto second leg.

Plan (written before any result): results/ROUND63_PLAN.md
    python tools/round63.py     -> results/round63/results.txt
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
import round52 as R52  # noqa: E402

R30, R29, R28 = R52.R30, R52.R29, R52.R28
OUT = ROOT / "results/round63"
PER = R28.PER
SYMS = ["BTCUSD", "ETHUSD"]
FILTERS = ("LOW-SPREAD", "US-HOURS")


def spread_info(sym):
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    d = pd.Series(m.sp, index=pd.DatetimeIndex(m.t)).groupby(pd.DatetimeIndex(m.t).normalize()).median()
    typ = d.rolling(30, min_periods=10).median().shift(1)          # known before each day starts
    return m, typ


def frame(tag, info):
    rows = []
    for s in SYMS:
        m, typ = info[s]
        tr = pickle.load(open(ROOT / f"results/round53/{tag}/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]
        for x in tr:
            tj = np.datetime64(x[1], "ns")
            j = int(np.searchsorted(m.t, tj))
            day = pd.Timestamp(tj).normalize()
            t_sp = typ.get(day, np.nan)
            rows.append((s, np.datetime64(x[0], "ns"), x[3], m.sp[min(j, m.n - 1)], t_sp, pd.Timestamp(tj)))
    df = pd.DataFrame(rows, columns=["sym", "T", "R", "sp", "typ", "tj"])
    df["per"] = R30.period(df["T"].to_numpy().astype("datetime64[ns]"))
    return df


def keep(df, flt):
    if flt == "LOW-SPREAD":
        return (df.sp <= df.typ) | df.typ.isna()
    return (df.tj.dt.dayofweek < 5) & (df.tj.dt.hour >= 8) & (df.tj.dt.hour < 17)


def main():
    pst = R28.pst
    rng = np.random.default_rng(63)
    OUT.mkdir(parents=True, exist_ok=True)
    info = {s: spread_info(s) for s in SYMS}
    df, dx = frame("today", info), frame("today_x1.5", info)
    L = ["Round 63: cost / liquidity filters on the 30-minute crypto second leg (plan: results/ROUND63_PLAN.md). Today's XM costs; "
         "$ = R x $33.", ""]
    npass = 0
    for flt in FILTERS:
        ok_all, parts = True, []
        for p in ("BUILD", "CHECK", "EXAM"):
            q = df[df.per == p].sort_values("T")
            k = keep(q, flt).to_numpy()
            R = q.R.to_numpy()
            Rk, Rr = R[k], R[~k]
            c1 = len(Rk) >= 3 and len(Rr) >= 3 and Rk.mean() > Rr.mean()
            draws = np.array([R[rng.choice(len(q), k.sum(), replace=False)].mean() for _ in range(1000)])
            beat = float((draws < Rk.mean()).mean())
            a, b = PER[p]
            T = q["T"].to_numpy().astype("datetime64[ns]")
            sa, sk = pst(T, R, a, b), pst(T[k], Rk, a, b)
            scaled = sk["usd_mo"] * (sa["dd"] / sk["dd"]) if sk.get("dd", 0) < 0 else np.inf
            c3 = scaled >= sa["usd_mo"]
            qx = dx[dx.per == p]
            kx = keep(qx, flt).to_numpy()
            c4 = qx.R.to_numpy()[kx].mean() > qx.R.to_numpy()[~kx].mean()
            ok = (Rk.mean() >= Rr.mean()) if p == "BUILD" else (c1 and beat >= 0.95 and c3 and c4)
            ok_all = ok_all and ok
            parts.append(f"{p}: kept {k.sum()} of {len(q)} avg {Rk.mean():+.3f}R vs removed {Rr.mean():+.3f}R, random {draws.mean():+.3f}R "
                         f"(beat {beat:.0%}); $/month all {sa['usd_mo']:+.0f} -> kept {sk['usd_mo']:+.0f} (at equal drop {scaled:+.0f}); drop "
                         f"{sa['dd']:,.0f} -> {sk['dd']:,.0f}; x1.5 ok {c4} -> {'ok' if ok else 'no'}")
        npass += ok_all
        L.append(f"   {flt}: {'PASS' if ok_all else 'fail'}{' (partly seen: weekend weakness noticed in round 62)' if flt == 'US-HOURS' else ''}")
        L += [f"      {x}" for x in parts]
    L.append("")
    L.append(f"Summary: {npass} of {len(FILTERS)} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
