"""Round 127 follow-up: the three setups on the 2 Step at small steps of higher risk."""
import itertools, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round127 as Q
R = Q.R; GR = list(itertools.product((.0075, .008, .0085, .009, .0095, .01), (.002, .00225, .0025, .00275, .003)))


def one(s):
    o = []
    for c in GR:
        res, t = Q.exam(s, c, Q.RULE["2 Step"]); f, how = Q.funded(s, c, Q.RULE["2 Step"]); w = Q.funded(t, c, Q.RULE["2 Step"], 730 - (t - s))[0] if res == "pass" and t - s < 730 else 0.0
        o.append((s, c, res, (t - s) / 30.44, f * 1e5 / 12, how != "alive", w * 1e5))
    R.TR["c"].clear(); return o


if __name__ == "__main__":
    L = []
    for slip in (0.0, .15):
        t = R.prep(slip)
        with Pool(5, R.init, (t,)) as p: d = pd.DataFrame(sum(p.map(one, R.START, chunksize=3), []), columns="s c res mo f lost w".split())
        d["e"] = np.where(d.s >= 2191, 1, 0); R.init(t); L.append("STRESS" if slip else "plain")
        for c in GR:
            a, b = (d[(d.c == c) & (d.e == e)] for e in (0, 1)); fall, mn, _, fl, ev = R.daily(0, R.ND, *c); z = np.r_[0, np.array(c) @ R.build(0, R.ND)[0]]
            z4 = lambda g: g[g.s + 730 <= R.ND].w.mean()
            L.append(f"  gold ${c[0]*1e5:,.0f} crypto ${c[1]*1e5:,.0f}: exam pass " + " / ".join(f"{100*(g.res=='pass').mean():.0f}" for g in (a, b)) + "%, failed " + " / ".join(f"{100*g.res.str.startswith('fail').mean():.0f}" for g in (a, b)) + "%, months " + " / ".join(f"{g.mo[g.res=='pass'].median():.1f}" for g in (a, b)) + " | funded $" + " / $".join(f"{g.f.mean():,.0f}" for g in (a, b)) + " a month, lost " + " / ".join(f"{100*g.lost.mean():.0f}" for g in (a, b)) + f"% | 24 months ${z4(a):,.0f} / ${z4(b):,.0f} | worst day {100*fall.max():.2f}%, days with 1% open loss {(fl<=-.01+1e-12).sum()}, worst drop ${1e5*(np.maximum.accumulate(z)-z).max():,.0f}")
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8")
