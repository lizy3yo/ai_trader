"""Round 133 follow-up: is a 50%+ win rate smoother? Months, years and money at the same worst drop. python results/round133/smooth.py"""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
P = Path(__file__).parent; g = pickle.load(open(P / "trades.pkl", "rb")); L = []
B = [k for k in g if k[0] == "B"]; Y = [("Y", "GOLD", "1h")]
base = {}
for n, ks in (("breakout, 3 markets", B), ("your rule, gold 1h", Y)):
    for e in ("BASE", "HALF 0.5R", "HALF 0.75R", "HALF 1R", "1R"):
        d = pd.concat([g[k][0][e] for k in ks]).sort_values("tout"); u = 33 * d.R
        m = u.groupby(d.tout.dt.to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0); y = u.groupby(d.tout.dt.year).sum()
        c = np.r_[0, u.cumsum()]; dd = (np.maximum.accumulate(c) - c).max(); base.setdefault(n, dd); neg = b = 0
        for v in m: neg = neg + 1 if v < 0 else 0; b = max(b, neg)
        L.append(f"{n} {e:10s}: wins {100 * (d.R > 0).mean():.0f}%, average month ${m.mean():.0f}, middle ${m.median():.0f}, months up {100 * (m > 0).mean():.0f}%, losing months in a row {b}, best ${m.max():.0f}, worst ${m.min():.0f}, years up {(y > 0).sum()}/10, worst drop ${dd:.0f}, average month at BASE's worst drop ${m.mean() * base[n] / dd:.0f} | average win ${u[d.R > 0].mean():.0f}, average loss ${u[d.R <= 0].mean():.0f}")
print("\n".join(L)); (P / "smooth.txt").write_text("\n".join(L), encoding="utf-8")
