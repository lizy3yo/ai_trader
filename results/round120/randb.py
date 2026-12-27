"""Part B gate passes vs random entries in the same 4h trend + structure (round 119's random step, same bar size, trend, stop and exit). Random runs use the plain-cross trade count."""
import sys
from multiprocessing import Pool
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round119 as U
e, s = U.ENT.index((20, 50)), U.ENT.index((8, 13, 21))
KEYS = [("15m", e, "E1", "LS", "RIDE"), ("15m", s, "E2", "LS", "RIDE"), ("1h", s, "E2", "LS", "RIDE")]
NAME = {KEYS[0]: ("15m", "T20"), KEYS[1]: ("15m", "T8"), KEYS[2]: ("1h", "T8")}


def job(q):
    U.task(q)
    r = U.rand_task((q, KEYS))
    (U.OUT / f"{q}.npz").unlink()
    return r


if __name__ == "__main__":
    with Pool(2) as p: rr = sum(p.map(job, ["BTCUSD", "ETHUSD"], chunksize=1), [])
    z = pd.DataFrame(rr, columns=["set", "run", "per", "s", "n"]); d = pd.read_pickle(Path(__file__).with_name("trades.pkl"))
    d = d[(d.part == "B") & (d.grp == "CRYPTO") & (d.ex == "RIDE")]; L = []
    for k, (tf, tr) in NAME.items():
        q = z[z.set.map(tuple) == k].groupby(["run", "per"])[["s", "n"]].sum(); q = (q.s / q.n).unstack()
        for cd, g in d[(d.tf == tf) & (d.tr == tr)].groupby("cd"):
            per = list(U.R.PER); mu = [g[g.per == p].R.mean() for p in per]; b = [100 * (q[c] < m).mean() for c, m in zip(q.columns, mu)]
            L.append(f"{tf} {tr} {cd:7} $ " + " / ".join(f"{m * 33:+.2f}" for m in mu) + " | random " + " / ".join(f"{q[c].mean() * 33:+.2f}" for c in q.columns) + " | beats " + " / ".join(f"{x:.0f}%" for x in b))
    print("\n".join(L)); Path(__file__).with_name("randb.txt").write_text("\n".join(L), encoding="utf-8")
