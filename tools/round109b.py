"""Round 109 follow-up: nearby settings of the crypto 1-hour bull flag (plan: results/ROUND109_PLAN.md, "Follow-up plan").

    python tools/round109b.py   -> results/round109/robust.txt
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round108 as P  # noqa: E402

R = P.R
BASE = dict(tf="1h", pole=4.0, lo=0.2, hi=0.6, length=15)
VERS = {"base": {}, "pole 3": {"pole": 3.0}, "pole 3.5": {"pole": 3.5}, "pole 4.5": {"pole": 4.5}, "pole 5": {"pole": 5.0},
        "pullback 20-50%": {"hi": 0.5}, "pullback 10-60%": {"lo": 0.1}, "pullback 20-70%": {"hi": 0.7},
        "length 10": {"length": 10}, "length 20": {"length": 20}, "30m bars": {"tf": "30m"}, "2h bars": {"tf": "2h"}}
_make = P.X.make_bars


def make_bars(m, tf):
    """round100.make_bars plus 30m and 2h bars."""
    if tf not in ("30m", "2h"):
        return _make(m, tf)
    mins = 30 if tf == "30m" else 120
    key = m.t.astype("datetime64[m]").astype("int64") // mins
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[cut[1:], m.n]
    H, Lo = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut)
    keep = (ends - cut) >= mins // 2
    cut, ends, H, Lo = cut[keep], ends[keep], H[keep], Lo[keep]
    C = m.c[ends - 1]
    pc = np.r_[np.nan, C[:-1]]
    tr = np.fmax(H - Lo, np.fmax(np.abs(H - pc), np.abs(Lo - pc)))
    return {"cut": cut, "O": m.o[cut], "H": H, "L": Lo, "C": C, "t": m.t[cut], "nb": len(cut),
            "atr": pd.Series(tr).rolling(14).mean().to_numpy()}


def flags(x, v):
    """Same flag rule as round108.patterns, buy side, with adjustable settings."""
    hi, lo, c, ph, pl, _ = x.view[1]
    A, nb, out, fired = x.A, x.nb, [], set()
    ev = np.unique(np.r_[ph, pl]) + P.NP
    ev = ev[(ev >= P.WARM) & (ev < nb)]
    for e, nxt in zip(ev, np.r_[ev[1:], nb]):
        qh, ql = int(np.searchsorted(ph, e - P.NP, "right")), int(np.searchsorted(pl, e - P.NP, "right"))
        if qh < 3 or ql < 3 or not np.isfinite(A[e]):
            continue
        h1, h2, l2 = ph[qh - 2], ph[qh - 1], pl[ql - 1]
        if h2 in fired or not (h1 < l2 < h2 and l2 - h1 <= v["length"]):
            continue
        pole = hi[h1] - lo[l2]
        if pole < v["pole"] * A[e] or not v["lo"] <= (hi[h2] - lo[l2]) / pole <= v["hi"]:
            continue
        ks = np.arange(e, min(nxt, max(h2, l2) + 30))
        hit = np.flatnonzero((c[ks] < lo[l2]) & (c[ks - 1] >= lo[l2]))
        if len(hit):
            fired.add(h2)
            out.append((int(ks[hit[0]]), hi[h2]))
    return [z for z in sorted(out) if x.down[z[0]] == 1]


def task(sym):
    P.X.make_bars = make_bars
    m = R.R28.Mkt(sym)
    ctx, rows = {}, []
    for name, ch in VERS.items():
        v = dict(BASE, **ch)
        x = ctx.get(v["tf"]) or ctx.setdefault(v["tf"], P.Ctx(m, v["tf"]))
        rows += P.run(x, flags(x, v), 1, "V", (sym, name))
    return rows


def main():
    with Pool(2) as p:
        rows = [r for part in p.map(task, ["BTCUSD", "ETHUSD"]) for r in part]
    d = pd.DataFrame(rows, columns=["sym", "ver", "t", "k", "d", "R1", "R15", "ratio", "tin", "tout"])
    d["per"] = d.t.map(R.per_of)
    d = d[d.per.notna()]
    L = ["Crypto bull flag, buy with the trend, invalidation exit. $ = $10 risk a trade", ""]

    def row(nm, g):
        r = {p: R.st_(g[g.per == p].R1) for p in R.PER}
        ok = all(r[p][1] > 0 for p in R.PER)
        L.append(f"  {nm:22} " + " | ".join(f"{p[:1]} n {r[p][0]:4d} win {r[p][3]:3.0f}% ${r[p][1] * 10:+5.2f} t{r[p][2]:+4.1f}"
                                            for p in R.PER) + ("  all 3 +" if ok else ""))
        return ok
    n = 0
    for v in VERS:
        ok = row(v, d[d.ver == v])
        n += ok and v != "base"
    L.append("")
    b = d[d.ver == "base"]
    for s, g in b.groupby("sym"):
        row(f"base {s}", g)
    L += ["", f"neighbours positive in all three periods: {n} of {len(VERS) - 1}", "base by year: "
          + "  ".join(f"{y} ${v * 10:+.0f}" for y, v in b.groupby(pd.DatetimeIndex(b.t).year).R1.sum().items()),
          f"share of all profit from the 5 best trades: {100 * b.R1.nlargest(5).sum() / b.R1.sum():.0f}%"]
    (R.ROOT / "results/round109/robust.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
