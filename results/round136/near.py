"""Round 136: the charts next to 15m, gold, CLOSE entry, both checks. python results/round136/near.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round136 as Z
E = Z.E
TF = {"10m": 10, "12m": 12, "15m": 15, "20m": 20, "30m": 30}


def setup():
    E.U.TFS.update(TF); E.PARTS.update({t: 1 for t in TF}); full = Z.signals
    E.signals = lambda *a: {k: v for k, v in full(*a).items() if k[1] == "CLOSE"}


def job(tf):
    return E.sims(("GOLD", tf, 0, 1))


if __name__ == "__main__":
    setup()
    with Pool(5, setup) as p: D = E.gather(p.map(job, TF, chunksize=1))
    L = []
    for g in (5, 3):
        for chk in (True, False):
            for tf in TF:
                t, s = D["GOLD", tf, 1]; b = E.book(t, s["Z", "CLOSE"], g, chk); y = (33 * b[f"r{g}"]).groupby(pd.DatetimeIndex(b.tin).year).sum()
                L.append(f"{tf} {g}R {'checks' if chk else 'no checks'}: {E.show(t, s['Z', 'CLOSE'], g, chk)} | years up {(y > 0).sum()}/10 | {' '.join(f'{v:.0f}' for v in y)}")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
