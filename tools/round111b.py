"""Round 111 check (after the results): do the four re-entry trades survive nearby settings and worse fills?
    python tools/round111b.py -> results/round111/robust.txt"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round111 as Z  # noqa: E402

TR = [("CRYPTO", "4h", "SPIKE"), ("CRYPTO", "4h", "KELT"), ("CRYPTO", "4h", "BRK"), ("GOLD", "30m", "SPIKE")]
# name -> (entry level multiplier, stop in ATR, trend EMA, extra slippage per side as a share of price)
V = {"as tested": (1, 1, 24, 0), "entry 25% easier": (.75, 1, 24, 0), "entry 25% harder": (1.25, 1, 24, 0), "stop 0.75 ATR": (1, .75, 24, 0),
     "stop 1.5 ATR": (1, 1.5, 24, 0), "EMA16 exit": (1, 1, 16, 0), "EMA36 exit": (1, 1, 36, 0), "slippage 0.02% a side": (1, 1, 24, .0002),
     "slippage 0.05% a side": (1, 1, 24, .0005), "bars start later": (1, 1, 24, 0)}


def entries(B, tf, name, lv):
    C, a, mid = B["C"], B["a"], B["mid"]
    if name == "KELT":
        on = C - mid > 2 * lv * a
    elif name == "BRK":
        on = C > pd.Series(B["H"]).rolling(int(20 * lv * Z.BARS[tf])).max().shift(1).to_numpy()
    else:
        on = np.r_[False, np.diff(C) > 2 * lv * a[:-1]]
    on &= C > mid
    s = on & ~np.r_[False, on[:-1]]
    s[:100] = False
    return np.flatnonzero(s)


def job(a):
    sym, tf, name, v = a
    lv, stop, ema, slip = V[v]
    m = R.R28.Mkt(sym)
    if v == "bars start later":            # 4h bars shifted 2 hours, 30m bars shifted 15 minutes: times moved, prices unchanged
        m.t = m.t + np.timedelta64(120 if tf == "4h" else 15, "m")
    B = Z.prep(m, tf)
    B["mid"] = pd.Series(B["C"]).ewm(span=ema, adjust=False).mean().to_numpy()
    Z.STYLES["RE"] = stop
    Z.entries = lambda B_, tf_, n_, d_: entries(B_, tf_, n_, lv)
    return [(a, pd.Timestamp(m.t[u[0][0]]), sum(r - 2 * slip / q for _, _, r, q in u)) for _, _, u in Z.run(m, B, tf, name, 1, "RE")]


def main():
    jobs = [(s, tf, n, v) for g, tf, n in TR for s in Z.SYMS[g] for v in V]
    with Pool(5, maxtasksperchild=8) as p:
        d = pd.DataFrame([(s, tf, n, v, t, r) for rows in p.map(job, jobs, chunksize=1) for (s, tf, n, v), t, r in rows], columns=["s", "tf", "n", "v", "t", "R"])
    d["p"] = d.t.map(R.per_of)
    out = ["Round 111 check: re-entry trades, nearby settings and worse fills (avg R per campaign 2017-22 / 2023-24 / 2025-26)"]
    for g, tf, n in TR:
        h = d[(d.n == n) & d.s.isin(Z.SYMS[g])]
        out.append(f"{g} {tf} {n} buy RE")
        for v in V:
            x = h[h.v == v]
            a = [x[x.p == p].R.mean() for p in R.PER]
            e = x[x.p.isin(["CHECK", "EXAM"])].R.sort_values()
            out.append(f"   {v:22} " + " / ".join(f"{q:+.2f}" for q in a) + f"   n {x.p.notna().sum():4d}   2023-26 total {e.sum():+6.0f}R, without its best 5 {e[:-5].sum():+6.0f}R"
                       + ("" if all(q > 0 for q in a) else "   <- a losing period"))
        for s in Z.SYMS[g] if g == "CRYPTO" else ():
            x = h[(h.v == "as tested") & (h.s == s)]
            out.append(f"   only {s:17} " + " / ".join(f"{x[x.p == p].R.mean():+.2f}" for p in R.PER))
    print("\n".join(out))
    (Z.OUT / "robust.txt").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
