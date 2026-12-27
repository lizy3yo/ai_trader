"""Round 141 luck check: the 1,225 cross-back versions (CHECKS) with their signals moved to other days. Same market, hours, trend side and holding times, wrong moments.
    python results/round141/luck.py SYM MINS [shuffles] [workers]"""
import pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round141 as Z
def init(sym, mins):
    global b, U, o, sp, dd, g1, g2
    m, b = Z.setup(sym, mins); j = b["j"]; o, sp = m.o[j], m.sp[j]; dd = {d: b["side"][d][1] for d in (1, -1)}; g1, g2 = b["grp"][1][2], b["grp"][-1][2]
    E = [Z.ema(b["C"], n).astype(np.float32) for n in range(1, 51)]; U = []
    for a, c in Z.PAIRS: up = E[a - 1] > E[c - 1]; sw = np.flatnonzero(up[1:] != up[:-1]) + 1; U.append((sw.astype(np.int32), up[sw]))
def one(shift):
    nb, res = b["nb"], []
    for sw, u in U:
        i = sw[:-1] + shift; x = sw[1:] + shift; w = (i >= nb) & (x >= nb); i = np.where(w, i - nb, i); x = np.where(w, x - nb, x); keep = x < nb; i, x, s = i[keep], x[keep], np.where(u[:-1][keep], 1, -1)
        on = np.where(s > 0, g1[i], g2[i]); i, x, s = i[on], x[on], s[on]; r = ((o[x] - o[i]) * s - np.where(s > 0, sp[i], sp[x])) / np.where(s > 0, dd[1][i], dd[-1][i]); p = b["per"][i]
        n, z = np.bincount(p, minlength=3), np.bincount(p, r, 3); res.append((n.min() >= 15 and z.min() > 0, r.mean() / r.std() * len(r) ** .5))
    q = np.array(res, float); return int(q[:, 0].sum()), q[:, 1].max()
if __name__ == "__main__":
    sym, mins = sys.argv[1], int(sys.argv[2]); N, k = int(sys.argv[3]), int(sys.argv[4]); day = 1380 // mins; sh = np.random.default_rng(5).integers(20, 2300, N) * day
    with Pool(k, init, (sym, mins)) as p: a = p.apply_async(one, (0,)); q = p.map(one, [int(v) for v in sh], chunksize=2); real = a.get()
    q = np.array(q); s = f"{sym} {mins}m cross back, CHECKS: real {real[0]} of 1,225 make money in every period, best t {real[1]:.2f} | moved to other days ({N}x): middle {np.median(q[:, 0]):.0f}, as many or more {100 * (q[:, 0] >= real[0]).mean():.0f}%, best t as good {100 * (q[:, 1] >= real[1]).mean():.0f}%"
    print(s); open(H / "luck.txt", "a", encoding="utf-8").write(s + "\n")
