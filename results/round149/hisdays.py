import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import numpy as np, pandas as pd, round149b as B
D = {s: B.prepare(s) for s in B.PAIR}; f = lambda x: str(np.datetime64(int(x), "m"))[11:]
for d in pd.date_range("2026-05-26", "2026-06-01", freq="B"):
    k = int(d.to_numpy().astype("datetime64[D]").astype(int))
    for s in B.PAIR:
        W = D[s]; t = W["t"]; a, b, lv = B.draws(W, k); g = {}
        for side, px, fo, q in lv:
            if q < b and k * 1440 + 480 <= t[q] < k * 1440 + 680: g.setdefault((f(t[q]), "HIGH" if side < 0 else "LOW"), []).append(f"{px:.0f}<{f(t[fo])}")
        print("\n##", d.date(), d.day_name()[:3], s, "| sweeps:", "; ".join(f"{x[0]} {x[1]} {','.join(v)}" for x, v in sorted(g.items())))
        e = W["five"][0]; q = np.arange(*np.searchsorted(e, (k * 1440 + 480, k * 1440 + 681))); print("   5m:", " ".join(f"{f(e[i])}{'+' if W['e5'][i] > 0 else '-'}" for i in q if W["e5"][i]))
        x = np.searchsorted(t, [k * 1440 + m for m in (480, 540, 570, 575, 580, 585, 590, 600, 610, 620, 630, 645, 660, 720, 840, 959)]); print("   price:", " ".join(f"{f(t[i])}={W['o'][i]:.0f}" for i in x))
        up, dn = W["e1"]; q = np.arange(*np.searchsorted(t, (k * 1440 + 570, k * 1440 + 640))); st = 0; r = []
        for i in q:
            v = 1 if up[i] else -1 if dn[i] else 0
            if v and v != st: r.append(f"{f(t[i])}{'+' if v > 0 else '-'}"); st = v
        print("   1m flips:", " ".join(r))
