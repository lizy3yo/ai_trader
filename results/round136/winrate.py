"""Round 136: win rate against money, gold 15m CLOSE entry with both checks, targets 0.5 to 8R. python results/round136/winrate.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round136 as Z
E = Z.E
TG = (.5, 1, 1.5, 2, 3, 4, 5, 6, 8)


def job(k):
    E.TG = TG; full = Z.signals; E.signals = lambda *a: {q: v for q, v in full(*a).items() if q[1] == "CLOSE"}
    return E.sims(("GOLD", "15m", k, 1))


if __name__ == "__main__":
    with Pool(2) as p: t, s = E.gather(p.map(job, range(2), chunksize=1))["GOLD", "15m", 1]
    L = []
    for g in TG:
        b = E.book(t, s["Z", "CLOSE"], g, True); r = 33 * b[f"r{g}"]; y = r.groupby(pd.DatetimeIndex(b.tin).year).sum()
        L.append(f"{g}R: {E.show(t, s['Z', 'CLOSE'], g, True)} | average win ${r[r > 0].mean():.0f}, loss ${r[r <= 0].mean():.0f}, years up {(y > 0).sum()}/10")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
