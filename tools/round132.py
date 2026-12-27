"""Round 132: the 20/50 pullback only when the 20 EMA held (no candle closed past it). Plan: results/ROUND132_PLAN.md"""
import functools
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round130 as X  # noqa: E402
S, OUT = X.S, X.R.Y.ROOT / "results/round132"
BASE = S.signals
BODY, WICK = S.CDS.index(("BODY", "ENG+CL", "ALL")), S.CDS.index(("WICK", "ENG+CL", "ALL"))
VARS = ("NOW", "ONE", "ZERO", "TWO", "THREE", "SKIPPED")
TF, SYM = ("5m", "15m", "30m", "1h"), ("GOLD", "BTCUSD", "ETHUSD")
PER = (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2027", 23))


def signals(var, b, O, s, d):
    sig = BASE(b, O, s, d)
    if var == "NOW":
        return {0: sig[BODY]}
    f, o, c = d * b["E"][s[0]], d * O, d * b["C"]
    n = np.arange(b["nb"])
    away = np.maximum.accumulate(np.where(np.minimum(o, c) > f, n, 0))
    cum = np.cumsum(c <= f)
    past = lambda y: cum[y - 1] - cum[away[y - 1]]  # noqa: E731      closes past the 20 since the last whole body on the right side
    y = sig[WICK if var == "ZERO" else BODY]
    k, back = past(y), c[y] > f[y]
    return {0: y[{"ONE": (k <= 1) & back, "ZERO": (k == 0) & back, "TWO": (k <= 2) & back, "THREE": (k <= 3) & back, "SKIPPED": k >= 2}[var]]}


def job(a):
    X.SETS = {k: X.SETS[k] for k in ("P", "P2")}
    X.U.World = functools.lru_cache(None)(X.U.World)
    out = {}
    for v in VARS:
        S.signals = functools.partial(signals, v)
        _, r, ex = X.job(a)
        out[v] = {k: [dict(sym=q["sym"], tin=q["tin"], tout=q["tout"], d=q["d"], R=q["R"], z=q["z"]) for q in r[k, False]] for k in ("P", "P2")}, ex
    return a, out


def per(d):
    return [33 * d.R[(d.tin >= a) & (d.tin < b)].sum() / m for a, b, m in PER]


def line(d):
    o = d.sort_values("tout")
    c = np.r_[0, 33 * o.R.cumsum()]
    run = best = 0
    for r in o.R:
        run = run + 1 if r <= 0 else 0
        best = max(best, run)
    e = [33 * d.R[(d.tin >= a) & (d.tin < b)].mean() for a, b, _ in PER]
    return (f"{len(d):5d} trades, wins {100 * (d.R > 0).mean():3.0f}%, $ a month {' / '.join(f'{v:.0f}' for v in per(d))} (average {33 * d.R.sum() / 119:.0f}), $ a trade {' / '.join(f'{v:.2f}' for v in e)}, "
            f"losses in a row {best}, worst drop ${(np.maximum.accumulate(c) - c).max():,.0f} | buys ${33 * d.R[d.d > 0].sum():,.0f}, sells ${33 * d.R[d.d < 0].sum():,.0f}")


def main():
    with Pool(5) as p:
        got = dict(p.map(job, [(s, t) for t in TF for s in SYM], chunksize=1))
    pickle.dump(got, open(OUT / "trades.pkl", "wb"))
    L, rng = [], np.random.default_rng(132)
    for tf in TF[::-1]:
        for k in ("P", "P2"):
            L.append(f"=== {tf}, {'gold 5R, crypto no target' if k == 'P' else '2R target on all'}")
            D = {v: pd.DataFrame(sum((got[s, tf][v][0][k] for s in SYM), [])).drop(columns="z") for v in VARS}
            for v, d in D.items():
                luck = ""
                if v in ("ONE", "ZERO"):
                    r = D["NOW"].R.to_numpy()
                    q = min(len(d), len(r))
                    luck = f" | random pick as good {100 * np.mean([rng.choice(r, q, False).mean() >= d.R.mean() for _ in range(4000)]):.0f}%"
                L.append(f"  {v:7s} {line(d)}{luck}")
                if v in ("NOW", "ONE", "ZERO"):
                    L.append("          " + " | ".join(f"{s} {' / '.join(f'{x:.0f}' for x in per(g))} (n {len(g)}, wins {100 * (g.R > 0).mean():.0f}%)" for s, g in d.groupby("sym")))
    print("\n".join(L))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
