"""Round 127: money in the first 24 months from buying, 1 Step at gold 0.6% / crypto 0.15% in both stages (chosen after seeing results.txt) against the 2 Step; and the month table."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round127 as Q
R = Q.R
if __name__ == "__main__":
    L = []
    for slip in (0.0, .15):
        t = R.prep(slip)
        with Pool(4, R.init, (t,)) as p: w = p.map(Q.whole, [(s, n, c, c) for n, c in (("1 Step", (.006, .0015)), ("2 Step", Q.OLD)) for s in R.START if s + 730 <= R.ND], chunksize=4)
        d = pd.DataFrame(w, columns=["s", "n", "paid", "res"]); d["paid"] *= 1e5; d["era"] = np.where(d.s >= 2191, "2023-24", "2017-22")
        for (e, n), g in d.groupby(["era", "n"]):
            L.append(f"{'STRESS ' if slip else ''}{e} {n}: first 24 months average ${g.paid.mean():,.0f} (${g.paid.mean()/24:,.0f} a month), middle ${g.paid.median():,.0f}, nothing paid {100*(g.paid==0).mean():.0f}%, passed {100*(g.res=='pass').mean():.0f}%, failed {100*g.res.str.startswith('fail').mean():.0f}%")
        q = d.pivot(index="s", columns="n", values="paid"); L.append(f"  1 Step paid more in {100*(q['1 Step']>q['2 Step']).mean():.0f}% of the starts, less in {100*(q['1 Step']<q['2 Step']).mean():.0f}%")
    m = pd.read_csv(ROOT / "results/round126/months.csv"); m["usd"] = m["sum"] * np.where(m.sym == "GOLD", 600, 150)
    a = m.groupby(["y", "m"]).usd.sum(); z = np.r_[a.to_numpy(), np.zeros(119 - len(a))]
    L.append(f"account profit at $600 / $150: average ${a.sum()/119:,.0f} a month, middle ${np.median(z):,.0f}, best {a.idxmax()} ${a.max():,.0f}, worst {a.idxmin()} ${a.min():,.0f}, up {100*(z>0).mean():.0f}%; years " + ", ".join(f"{y} {v:,.0f}" for y, v in a.groupby("y").sum().items()))
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
