"""Round 147: some days again, minute by minute with plain loops. python results/round147/check.py"""
import pickle, sys
from pathlib import Path
sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd
W = R.U.World("GOLD"); m, B4 = W.m, W.B4; t = pd.DatetimeIndex(m.t); rng = np.random.default_rng(3); n = bad = 0
def day_trade(q, op, size, how, st, f, tp):
    a, z = int(m.cut[q]), int(m.ends[q]); mm = ((m.mins[a:z] + 420) % 1440).tolist(); s0 = (op + 420) % 1440
    if op < 0: hi, lo, s1 = m.DH[q - 1], m.DL[q - 1], 0
    else:
        r = [a + i for i, c in enumerate(mm) if s0 <= c < s0 + size]; s1 = s0 + size
        if len(r) < size * .6: return None
        hi, lo = max(m.h[r]), min(m.l[r])
    bars = {}
    for i, c in enumerate(mm):
        if s1 <= c < 1375: bars.setdefault(c // 5, []).append(a + i)
    B = [(v[0], v[-1] + 1, m.o[v[0]], max(m.h[v]), min(m.l[v]), m.c[v[-1]]) for v in bars.values() if len(v) >= 1]
    def tr(j):
        k = int(np.searchsorted(B4["end"], j, "right")) - 1; c, e = B4["C"][k], B4["E"]
        return 1 if c > e[200][k] and e[20][k] > e[50][k] else -1 if c < e[200][k] and e[20][k] < e[50][k] else 0
    want = tr(B[0][1]) if f else 0
    if f and not want: return None
    brk = None; far = None
    for s, e, o, h, l, c in B:
        side = 1 if c > hi else -1 if c < lo else 0; d = 0
        if brk is None:
            if side and (not f or side == (want if how != "FADE" else -want)):
                brk, far = side, (h if side > 0 else l)
                if how == "BREAK": d = side
        elif how == "FADE":
            far = max(far, h) if brk > 0 else min(far, l)
            if lo < c < hi: d = -brk
        else:
            lev = hi if brk > 0 else lo
            if (l <= lev and c > lev and c > o) if brk > 0 else (h >= lev and c < lev and c < o): d = brk
            elif (c < (hi + lo) / 2) if brk > 0 else (c > (hi + lo) / 2): return None
        if d: break
    else: return None
    if f and tr(e) != d: return None
    out = a + next((i for i, c in enumerate(mm) if c >= 1435), z - a - 1); out = min(out, z - 1)
    if e >= out - 5: return None
    px = m.o[e] + (m.sp[e] if d > 0 else 0); stop = far if how == "FADE" else (hi + lo) / 2 if st == "mid" else lo if d > 0 else hi; stop += m.sp[e] if d < 0 else 0
    if (px - stop) * d < 5 * m.sp[e]: return None
    dist = abs(px - stop); tgt = px + d * tp * dist
    for x in range(e, out):
        w, g = (m.l[x], m.h[x]) if d > 0 else (m.h[x] + m.sp[x], m.l[x] + m.sp[x]); op_ = m.o[x] + (m.sp[x] if d < 0 else 0)
        if (w <= stop) if d > 0 else (w >= stop): p = stop if x == e else (min(stop, op_) if d > 0 else max(stop, op_)); break
        if x > e and ((g >= tgt) if d > 0 else (g <= tgt)): p = max(tgt, op_) if d > 0 else min(tgt, op_); break
    else: p = m.o[out] + (m.sp[out] if d < 0 else 0)
    return ((p - px) * d - .07) / dist
for name in ("1080_180", "480_570", "0_-1"):
    res, _ = pickle.load(open(H / f"{name}.pkl", "rb")); keys = list(res)
    for k in rng.choice(len(keys), 14, replace=False):
        key = keys[k]; got = {int(v[0]): v for v in res[key]}
        for q in rng.choice(np.arange(60, len(m.cut)), 12, replace=False):
            a = int(rng.integers(0, 4)); z = day_trade(int(q), *key, (1, 2, 3, 5)[a]); g = got.get(int(q)); n += 1
            if m.ends[q] - m.cut[q] < 600: z = None
            if (z is None) != (g is None) or (z is not None and abs(z - g[4 + 2 * a]) > 1e-6): bad += 1; print("different", key, q, z, None if g is None else g[4 + 2 * a])
print("checked", n, "day and version pairs, different:", bad)
