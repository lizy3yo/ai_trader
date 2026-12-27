"""Round 135: the best versions on Bitcoin, Ethereum and at 1.5x spread on gold. python results/round135/others.py"""
import pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round135 as E


def one(a):
    sym, sx, tf, vs = a
    E.SETS = sorted({v[1] for v, _ in vs}, key=str); E.PARTS = {tf: 1}
    D = E.gather([E.sims((sym, tf, 0, sx))]); t, S = D[sym, tf, sx]
    return [f"  {sym}{' 1.5x spread' if sx != 1 else ''} {tf} {E.nm(v[1])} {v[2]} {'+checks' if v[3] else 'no checks'} {g}R: {E.show(t, S[v[1], v[2]], g, v[3])}" for v, g in vs]


if __name__ == "__main__":
    fin = pickle.load(open(E.OUT / "search.pkl", "rb"))[6][:4] + [(("15m", (20, 50), "PULL", True), 5), (("15m", (20, 50, 200), "PULL", True), 5), (("1h", (20, 50, 200), "CROSS", True), 3), (("1h", (20, 50), "CROSS", True), 3), (("1h", (13, 20), "CROSS", True), 5)]; tfs = sorted({v[0] for v, _ in fin})
    jobs = [(s, x, tf, [f for f in fin if f[0][0] == tf]) for tf in tfs for s, x in (("GOLD", 1.5), ("BTCUSD", 1), ("ETHUSD", 1))]
    with Pool(5) as p: L = sum(p.map(one, jobs, chunksize=1), [])
    (E.OUT / "others.txt").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L))
