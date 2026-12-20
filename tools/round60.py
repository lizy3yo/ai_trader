"""Round 60: storm-score filters on the crypto second leg (30-minute round 53, 2-hour round 51).

Plan (written before any result): results/ROUND60_PLAN.md
    python tools/round60.py     -> results/round60/results.txt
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
import round32 as R32  # noqa: E402

R30, R28 = R32.R30, R32.R28
OUT = ROOT / "results/round60"
PER = R28.PER
SYMS = ["BTCUSD", "ETHUSD"]
SYSTEMS = ("SECOND-30M", "SECOND-2H")
FILTERS = ("STORM-ONLY", "NOT-CALM")


def trades(system, tag):
    rows = []
    for s in SYMS:
        if system == "SECOND-30M":
            tr = pickle.load(open(ROOT / f"results/round53/{tag}/sl_{s}.pkl", "rb"))["res"]["SECOND-30M"]
        else:
            tr = pickle.load(open(ROOT / f"results/round51/{tag}/trades.pkl", "rb"))[s]["res"][2]
        rows += [(s, np.datetime64(x[0], "ns"), x[3]) for x in tr]
    return pd.DataFrame(rows, columns=["sym", "T", "R"])


def collect(system, tag, storms):
    df = trades(system, tag)
    df["per"] = R30.period(df["T"].to_numpy().astype("datetime64[ns]"))
    df["score"] = np.nan
    for sym, q in df.groupby("sym"):
        df.loc[q.index, "score"] = R32.score_at(storms[sym], q["T"].to_numpy())
    for nm, qq in (("c30", 0.3), ("c70", 0.7)):
        df[nm] = [storms[s][2][p][qq] if p else np.nan for s, p in zip(df["sym"], df["per"])]
    return df


def keep(df, flt):
    return (df["score"] >= df["c70"]) if flt == "STORM-ONLY" else (df["score"] >= df["c30"])


def main():
    pst = R28.pst
    rng = np.random.default_rng(60)
    OUT.mkdir(parents=True, exist_ok=True)
    storms = R32.storm_tables()
    L = ["Round 60: storm-score filters on the crypto second leg (plan: results/ROUND60_PLAN.md). Today's XM costs; $ = R x $33.", ""]
    npass, nc = 0, 0
    for sysn in SYSTEMS:
        df, dx = collect(sysn, "today", storms), collect(sysn, "today_x1.5", storms)
        for flt in FILTERS:
            nc += 1
            ok_all, parts = True, []
            for p in ("BUILD", "CHECK", "EXAM"):
                q = df[(df.per == p) & df.score.notna()].sort_values("T")
                k = keep(q, flt).to_numpy()
                R = q.R.to_numpy()
                Rk, Rr = R[k], R[~k]
                c1 = len(Rk) >= 3 and len(Rr) >= 3 and Rk.mean() > Rr.mean()
                draws = np.array([R[rng.choice(len(q), k.sum(), replace=False)].mean() for _ in range(1000)])
                beat = float((draws < Rk.mean()).mean()) if len(Rk) else 0.0
                a, b = PER[p]
                T = q["T"].to_numpy().astype("datetime64[ns]")
                sa, sk = pst(T, R, a, b), pst(T[k], Rk, a, b)
                scaled = sk["usd_mo"] * (sa["dd"] / sk["dd"]) if sk.get("dd", 0) < 0 else np.inf
                c3 = scaled >= sa["usd_mo"]
                qx = dx[(dx.per == p) & dx.score.notna()]
                kx = keep(qx, flt).to_numpy()
                c4 = qx.R.to_numpy()[kx].mean() > qx.R.to_numpy()[~kx].mean()
                ok = c1 and beat >= 0.95 and c3 and c4
                if p != "BUILD":
                    ok_all = ok_all and ok
                parts.append(f"{p}{' (in-sample)' if p == 'BUILD' else ''}: kept {k.sum()} of {len(q)} avg {Rk.mean():+.3f}R vs removed "
                             f"{Rr.mean():+.3f}R, random {draws.mean():+.3f}R (beat {beat:.0%}); $/month all {sa['usd_mo']:+.0f} -> kept "
                             f"{sk['usd_mo']:+.0f} (at equal drop {scaled:+.0f}); drop {sa['dd']:,.0f} -> {sk['dd']:,.0f}; x1.5 ok {c4} -> "
                             f"{'ok' if ok else 'no'} | no score {int(((df.per == p) & df.score.isna()).sum())}")
            npass += ok_all
            L.append(f"   {sysn} {flt}: {'PASS' if ok_all else 'fail'}")
            L += [f"      {x}" for x in parts]
    L.append("")
    L.append(f"Summary: {npass} of {nc} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
