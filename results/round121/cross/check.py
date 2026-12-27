"""Part 2 signals against a plain loop over closed bars."""
import sys
sys.argv.append("cross")
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import round121 as T


def one(sym):
    M = T.Mkt(sym); rng = np.random.default_rng(9); n = bad = 0
    for s in [T.STACK, (20, 50), (8, 13, 20, 21, 50)] + [T.SETS[i] for i in rng.choice(78, 6, replace=False)]:
        for (tf, d), Q in M.tf.items():
            b = Q["b"]; got = M.signals(tf, d, s, s[0]); E = {k: (d * b["E"][k]).tolist() for k in s}
            C, O, H, L = b["C"], Q["O"], b["H"], b["L"]; z0 = int(rng.integers(1000, b["nb"] - 6000)); z1 = z0 + 4000
            lined = lambda i: all(all(E[x][i] > E[y][i] for x, y in zip(u, u[1:])) for u in T.ALIGN[s])
            for c in T.CD:
                ref, t = {}, None
                for i in range(z0, z1):
                    now = lined(i)
                    if now and not lined(i - 1): t = i
                    if not now: t = None
                    if t is None or i - t > 5: continue
                    g = d * (C[i] - O[i]) > 0; red = d * (C[i - 1] - O[i - 1]) < 0
                    if {"NONE": True, "COLOR": g, "CLOSE": C[i] > H[i - 1] if d > 0 else C[i] < L[i - 1], "ENGULF": g and red and d * (C[i] - O[i - 1]) >= 0 and d * (O[i] - C[i - 1]) <= 0}[c]:
                        ref[t] = i; t = None
                a = {(int(x), int(y)) for x, y in zip(*got[c]) if z0 + 10 <= x < z1 - 10}; r = {(x, y) for x, y in ref.items() if z0 + 10 <= x < z1 - 10}
                n += len(r); bad += len(a ^ r)
    return f"{sym}: {n} signals, different {bad}"


if __name__ == "__main__":
    with Pool(2) as p: o = p.map(one, ["GOLD", "BTCUSD"], chunksize=1)
    print("\n".join(o)); Path(__file__).with_name("check.txt").write_text("\n".join(o), encoding="utf-8")
