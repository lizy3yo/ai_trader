"""Round 144: every step stop between 1:1 and 1:5. python results/round144/grid.py 15m | 10m 20m 30m"""
import itertools, json, pickle, sys
from pathlib import Path
TFS = sys.argv[1:]; sys.argv = ["x"]; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ladder as L
import numpy as np, pandas as pd
V, W, m = L.V, L.W, L.m
VER = []
for tp in (1, 2, 3, 4, 5):
    for c in itertools.product(*[range(-1, k) for k in range(1, tp)]):
        if all(a <= b for a, b in zip(c, c[1:])): VER.append((tuple((k, l) for k, l in enumerate(c, 1) if l >= 0 and (k == 1 or l > c[k - 2])), tp))
assert len(VER) == len(set(VER)) == 64
HALF = [(((a, l),), 5) for a in np.arange(1, 5, .5) for l in np.arange(0, a, .5)]; HALF = [v for v in HALF if v not in VER]
lab = lambda v: (", ".join(f"1:{a:g} -> {'entry' if l == 0 else f'1:{l:g}'}" for a, l in v[0]) or "stop never moves") + f" | target 1:{v[1]}"
for tf in TFS:
    D = pickle.load(open(H / f"{tf}.pkl", "rb"))[0]; b = W.low(tf); side = np.sign(W.B4["C"] - W.B4["E"][200]); nx = {d: np.r_[V.F.next_true(side != d), W.B4["nb"]] for d in (1, -1)}; res = {v: [] for v in VER + HALF}
    for r, t in enumerate(D.itertuples()):
        k = b["k4"][int(np.searchsorted(b["end"], t.j))]; end = max(min(int(np.searchsorted(m.t, m.t[t.j] + V.U.CAP)), m.n - 1, max(int(np.r_[W.B4["end"], m.n - 1][nx[t.d][min(k + 1, W.B4["nb"])]]), t.j + 1)), t.j + 1)
        for v in res: res[v].append(L.play(t.j, t.d, t.dist, end, v[0], v[1], check=r % 75 == 0))
    D = pd.concat([D[["t", "d", "j", "dist"]], pd.DataFrame({str(v): z for v, z in res.items()})], axis=1); S = {v: V.stat(V.book(D, v, m.t)) for v in res}; NOW = ((), 5); s0 = S[NOW]; pickle.dump((D, S), open(H / f"grid_{tf}.pkl", "wb"))
    row = lambda v: f"{lab(v):58s} {S[v]['n']:4d} trades, wins {S[v]['win']:3.0f}%, ${S[v]['total']:8,.0f}, a month {S[v]['month']:5,.0f} ({' / '.join(f'{x:6,.0f}' for x in S[v]['P'])}), drop {S[v]['drop']:7,.0f}, per $100 {S[v]['per']:4.1f}, years up {S[v]['up']}"
    out = [f"=== {tf}: {len(res)} versions, more money than now {sum(s['total'] > s0['total'] for s in S.values())}, more per $ of drop {sum(s['per'] > s0['per'] for s in S.values())}"]
    for n, vs in (("whole steps", VER), ("half steps", HALF)): out += [f"-- {n}"] + [row(v) for v in sorted(vs, key=lambda v: -S[v]["total"])]
    (H / f"grid_{tf}.txt").write_text("\n".join(out), encoding="utf-8"); print(out[0]); print("now:", row(NOW)); print("\n".join(out[1:] if tf == "15m" else out[2:5]))
