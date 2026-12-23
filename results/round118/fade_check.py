"""Round 118: the three 'opposite' settings that passed the gate, against random entries (20 runs) and against our bots. Plan: results/ROUND118_PLAN.md (added section)."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extra as E
Q, R = E.Q, E.R
C = [("CRYPTO", "D", ("OB", 2, "any", "mid", "low", "T0")), ("CRYPTO", "D", ("OB", 2, "any", "mid", "3R", "T0")), ("GOLD", "4h", ("OB", 5, "any", "edge", "low", "T0"))]


def job(a):
    i, sym = a
    if i == "K":
        return "K", Q.Z.kelt(sym)
    if i == "G":
        return "G", Q.Z.goldbot()
    grp, tf, gr = C[i]
    df = E.load(); x = df[(df.sym == sym) & (df.tf == tf) & (df.g == Q.GRID.index(gr))]
    m = R.R28.Mkt(sym); rows = []; busy = -1
    for r in x.itertuples():
        j, d = int(np.searchsorted(m.t, np.datetime64(r.tin).astype(m.t.dtype))) + 1, -r.d
        if j <= busy or j >= m.n - 1: continue
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        if d * (px - r.xpx) <= 0: continue
        dist = abs(px - r.xpx); rr = d * (r.stop - px) / dist
        if rr <= 0.02: continue
        v, busy = Q.F.sim(m, j, px, d, r.xpx, m.n - 1, rr, 1.0, True)
        rows.append((sym, m.t[j], d, v, m.t[busy], r.per, dist / (abs(r.px - r.stop) / r.ratio), rr))
    rand = Q.rand_task((sym, tf, "T0", [(r[2], r[6], r[7], np.nan, r[5]) for r in rows], 218 + i))
    return i, rows, rand


if __name__ == "__main__":
    jobs = [("K", s) for s in Q.K.COINS] + [("G", None)] + [(i, s) for i, c in enumerate(C) for s in R.GROUPS[c[0]]]
    with Pool(8) as p:
        res = p.map(job, jobs, chunksize=1)
    kel = Q.K.frame([r for x in res if x[0] == "K" for r in x[1]]); gold = Q.K.frame([x for x in res if x[0] == "G"][0][1])
    L = []
    for i, (grp, tf, gr) in enumerate(C):
        g = pd.DataFrame([r for x in res if x[0] == i for r in x[1]], columns=["sym", "tin", "d", "R", "tout", "per", "ratio", "rr"])
        rr = pd.DataFrame([r for x in res if x[0] == i for r in x[2]], columns=["run", "per", "R"])
        mu = rr.groupby(["run", "per"]).R.mean().unstack()
        a = {q: g[g.per == q].R.mean() for q in R.PER}
        beat = [100 * (mu[q] < a[q]).mean() for q in R.PER]
        L.append(f"opposite of {grp} {tf} {Q.name(gr)}: $ " + " / ".join(f"{a[q] * R.DOL:+.2f}" for q in R.PER) + " | random $ " + " / ".join(f"{mu[q].mean() * R.DOL:+.2f}" for q in R.PER)
                 + " | beats " + " / ".join(f"{v:.0f}%" for v in beat) + f" -> {'yes' if min(beat) >= 90 else 'no'}")
        b = kel if grp == "CRYPTO" else gold
        W = Q.K.frame([(r.sym, r.tin, r.d, r.R, r.tin, r.tout) for r in g.itertuples()])
        k, c, t = ({q: Q.K.curve(z, q) for q in R.PER} for z in (b, W, pd.concat([b, W])))
        eq = lambda z: [z[q][0] * k[q][1] / z[q][1] for q in R.PER]
        L.append("    $ a week at the bot's own worst drop: bot " + " / ".join(f"{k[q][0]:+.1f}" for q in R.PER) + " | alone " + " / ".join(f"{v:+.1f}" for v in eq(c)) + " | together " + " / ".join(f"{v:+.1f}" for v in eq(t))
                 + f" | alone at $33 a trade: " + " / ".join(f"{c[q][0]:+.2f}" for q in R.PER) + f" | adds money {all(v > k[q][0] for v, q in zip(eq(t), R.PER))}")
    print("\n".join(L)); (Q.OUT / "fade_check.txt").write_text("\n".join(L), encoding="utf-8")
