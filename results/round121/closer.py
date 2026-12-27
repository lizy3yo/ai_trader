"""Round 121: closer look (information only, picked after seeing all periods) at the crypto survivors and the user's best gold / crypto versions."""
import sys, pickle
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round121 as T
I = lambda s, e, c, tf, tr, po, st, ex: int(np.ravel_multi_index((T.LINES.index((s, e)), T.CD.index(c), T.TFS.index(tf), T.TR.index(tr), T.PO.index(po), T.ST.index(st), T.EX.index(ex)), T.DIM))
C5 = (8, 13, 20, 21, 50)
W = {"GOLD": [I(T.STACK, 8, "COLOR", "1h", "T20", "ANY", "LOW1", "HOLD"), I((20, 50), 20, "COLOR", "1h", "T20", "ANY", "LOW1", "HOLD"), I((20, 50), 50, "COLOR", "1h", "T20", "ANY", "LOW1", "HOLD")],
     "CRYPTO": [I((9, 21), 9, "COLOR", "1h", "T8", "POC", "ATR2", "3R"), I(C5, 8, "CLOSE", "1h", "T20", "ANY", "ATR2", "HOLD"), I((20, 50), 20, "COLOR", "1h", "T20", "ANY", "ATR2", "HOLD")]}
if __name__ == "__main__":
    out, rng = [], np.random.default_rng(7); tr = T.trades(W)
    for g, cs in W.items():
        Z = {s: pickle.load(open(T.OUT / f"{s}.pkl", "rb")) for s in T.R.GROUPS[g]}
        for c in cs:
            q = tr[g, c]; li, ci, ti, ri, pi, si, xi = np.unravel_index(c, T.DIM); u = q.R * 33
            tot = np.zeros((500, 3)); n = np.zeros(3)
            for z in Z.values():
                for p in range(3):
                    for sd in (0, 1):
                        k = int(z["n"][c, p * 2 + sd]); P = z["pool"][T.TFS[ti], 1 - 2 * sd]
                        if k: tot[:, p] += rng.choice(P["R"][P["on"][T.TR[ri]] & (P["per"] == p)][:, si, int(T.TR[ri] == "T8"), xi], (500, k)).sum(1); n[p] += k
            mu = np.array([q[q.per == p].R.mean() for p in range(3)]); b = q[q.per == 0].R; nb = [x for x in T.neighbours(c)]
            pos = np.mean([np.all(sum(z["s"][x] for z in Z.values()) > 0) for x in nb])
            out.append(f"{g} {T.name(c)}\n   $ a trade {T.st(mu*33) if hasattr(T,'st') else ' / '.join(f'{v*33:+.2f}' for v in mu)} | t 2017-22 {b.mean()/b.std()*len(b)**.5:.1f} | random {' / '.join(f'{v*33:+.2f}' for v in (tot/n).mean(0))}, beats {' / '.join(f'{v:.0f}%' for v in 100*((tot/n)<mu).mean(0))} | neighbours positive {100*pos:.0f}%\n"
                       + "   buys " + " / ".join(f"{u[(q.d>0)&(q.per==p)].mean():+.2f}" for p in range(3)) + " | sells " + " / ".join(f"{u[(q.d<0)&(q.per==p)].mean():+.2f}" for p in range(3))
                       + f" | total ${u.sum():,.0f}, without best 5 ${u.sum()-u.nlargest(5).sum():,.0f}\n   " + T.Q.hand(q)[1])
    print("\n".join(out)); Path(__file__).with_name("closer.txt").write_text("\n".join(out), encoding="utf-8")
