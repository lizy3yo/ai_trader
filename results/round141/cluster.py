"""Round 141: the one group of 5m versions that makes money in every period: slow cross in the CHECKS hours, out when the lines cross back. With swaps, one trade at a time, 1.5x spread and other markets.
    python results/round141/cluster.py SYM [mins]"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round141 as Z
SYM, MINS = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5
SET = [(20, 50), (23, 50), (26, 44), (27, 43), (29, 40), (30, 40), (33, 37), (34, 36), (18, 33), (19, 31), (9, 21), (13, 34), (8, 21), (10, 20)]; MON = np.array([72, 24, 23]); L = []
m, b = Z.setup(SYM, MINS); E = {n: Z.ema(b["C"], n) for q in SET for n in q}; rng = np.random.default_rng(1)
def flips(q, stop=None, sx=1.0):
    up = E[q[0]] > E[q[1]]; sw = np.flatnonzero(up[1:] != up[:-1]) + 1; s = np.where(up[sw], 1, -1); nx = np.r_[sw[1:], b["nb"] - 1]; on = np.where(s > 0, b["grp"][1][2][sw], b["grp"][-1][2][sw]); return sw[on], nx[on], s[on]
def pay(i, x, s, sx=1.0, stop=None):
    j, y = b["j"][i], b["j"][x].copy(); px = m.o[j] + np.where(s > 0, m.sp[j] * sx, 0); d = np.where(s > 0, b["side"][1][1][i], b["side"][-1][1][i]); out = m.o[y] + np.where(s < 0, m.sp[y] * sx, 0)
    if stop:
        for k in range(len(j)):
            lv = px[k] - s[k] * stop * d[k]; h = np.flatnonzero(m.l[j[k]:y[k]] <= lv if s[k] > 0 else m.h[j[k]:y[k]] + m.sp[j[k]:y[k]] * sx >= lv)
            if len(h): y[k] = j[k] + h[0]; out[k] = lv if h[0] == 0 else (min(lv, m.o[y[k]]) if s[k] > 0 else max(lv, m.o[y[k]] + m.sp[y[k]] * sx))
    sw = (m.cum[m.rk[y]] - m.cum[m.rk[j]]) * np.where(s > 0, m.lng, m.sht) * px / m.ref
    return 33 * ((out - px) * s + sw) / d, y
def show(n, r, i):
    p = b["per"][i]; o = np.r_[0, np.cumsum(r)]; y = pd.Series(r).groupby(pd.DatetimeIndex(b["t"][i]).year).sum()
    return f"{n:34s} {len(r):5d} trades ({len(r) / 119:4.1f} a month) {100 * (r > 0).mean():3.0f}% | ${r.mean():5.1f} a trade | $ a month {' / '.join(f'{r[p == q].sum() / MON[q]:4.0f}' for q in range(3))} avg {r.sum() / 119:6.1f} | drop {(np.maximum.accumulate(o) - o).max():7,.0f} | t {r.mean() / r.std() * len(r) ** .5:4.1f} | worst trade {r.min():5.0f} best {r.max():5.0f} | years up {(y > 0).sum()}/10"
for q in SET:
    i, x, s = flips(q); r, _ = pay(i, x, s); hold = x - i; sim = []
    P = np.flatnonzero(b["grp"][1][2] | b["grp"][-1][2]); P = P[P < b["nb"] - 3000]
    for _ in range(200):
        k = rng.choice(P, len(i)); ss = np.where(b["grp"][1][2][k], 1, -1); sim.append(pay(k, np.minimum(k + rng.permutation(hold), b["nb"] - 1), ss)[0].mean())
    L.append(show(f"{SYM} {MINS}m {q[0]}/{q[1]} cross back", r, i) + f" | random as good {100 * np.mean(np.array(sim) >= r.mean()):.0f}%"); r2, _ = pay(i, x, s, 1.5); L[-1] += f" | 1.5x spread {r2.sum() / 119:.0f}"
    if q in ((26, 44), (20, 50)):
        for st in (1, 2): r3, _ = pay(i, x, s, 1, st); L.append(show(f"   with a stop at {st}x the risk", r3, i))
print("\n".join(L)); (H / f"cluster {SYM} {MINS}m.txt").write_text("\n".join(L), encoding="utf-8")
