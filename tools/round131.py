"""Round 131: which bots to put next to the breakout bot. Plan: results/ROUND131_PLAN.md
    python tools/round131.py team | prop"""
import itertools
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round128 as E  # noqa: E402
R, Q = E.R, E.Q
OUT = R.Y.ROOT / "results/round131"
CAND = ["Gold bot", "US100 breakout", "US500 breakout", "BTCUSD add-on", "ETHUSD add-on", "S&P 500 dip-buyer", "Japan 225 pullback"]
PER = (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2027", 23))
GRID = [("S", g, c, r) for g, c, r in itertools.product((.004, .006, .0075), (.0015, .002, .0025), (.0005, .001, .0015, .002, .0025, .003))]


def team():
    T, hand, _ = pickle.load(open(E.OUT / "paths.pkl", "rb"))
    d = pd.DataFrame([(x[0], R.G0[x[4]], 33 * x[7]) for x in T if x[0] in CAND] + [("Breakout", R.G0[z[2]], 33 * z[5]) for z in hand], columns=["n", "t", "u"]).sort_values("t", kind="stable")
    P = pd.period_range("2017-01", "2026-11", freq="M")

    def stat(names):
        g = d[d.n.isin(names)]
        o = []
        for a, b, k in PER + (("2023", "2027", 47), ("2017", "2027", 119)):
            v = g[(g.t >= a) & (g.t < b)].u
            c = np.r_[0, v.cumsum()]
            o.append((v.sum() / k, (np.maximum.accumulate(c) - c).max()))
        m = g.groupby(g.t.dt.to_period("M")).u.sum().reindex(P, fill_value=0)
        return o, m
    L = []

    def say(names, tag=""):
        o, m = stat(names)
        L.append(f"{tag:34} $ a month {' / '.join(f'{a:.0f}' for a, _ in o[:3])}, average {o[4][0]:.0f} | drop {' / '.join(f'{b:.0f}' for _, b in o[:3])}, all {o[4][1]:.0f} | $ a month per $100 of drop 2017-22 {100 * o[0][0] / o[0][1]:.1f}, 2023-26 {100 * o[3][0] / o[3][1]:.1f}"
                 f" | months up {100 * (m > 0).mean():.0f}%, worst month {m.min():.0f}, best {m.max():.0f}, middle {m.median():.0f}")
        return o
    b0, m0 = stat(["Breakout"])
    say(["Breakout"], "Breakout alone")
    for n in CAND:
        o = say(["Breakout", n], f"+ {n}")
        x = stat([n])[1]
        good = all(o[i][0] > b0[i][0] for i in range(3)) and all(o[i][0] / o[i][1] > b0[i][0] / b0[i][1] for i in (0, 3))
        L[-1] += f" | monthly correlation {np.corrcoef(m0, x)[0, 1]:+.2f} -> {'ADD' if good else 'no'}"
    now, teams = ["Breakout"], []
    while len(now) <= len(CAND):
        q = {n: (lambda o: o[0][0] / o[0][1])(stat(now + [n])[0]) for n in CAND if n not in now}
        now = now + [max(q, key=q.get)]
        teams.append(now[1:])
        say(now, f"step {len(teams)}: + {now[-1]}")
    pickle.dump(teams, open(OUT / "teams.pkl", "wb"))
    (OUT / "team.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


def setup(names, slip):
    E.SAME = tuple(n for n in CAND + ["Gold trend", "BTC Keltner", "ETH Keltner"] if n not in names)
    E.init(slip)


def one(a):
    d0, combos = a
    o = []
    for c in combos:
        res, t = Q.exam(d0, c, Q.RULE["2 Step"])
        paid, how = Q.funded(t, c, Q.RULE["2 Step"], 730 - (t - d0)) if res == "pass" and t - d0 < 730 else (0.0, "none")
        o.append((d0, "2 Step", c, res, (t - d0) / 30.44, paid * 1e5, how) + Q.funded(d0, c, Q.RULE["2 Step"]))
    E.C.clear()
    return o


def prop(which):
    S24 = [s for s in R.START if s + 730 <= R.ND]
    names = pickle.load(open(OUT / "teams.pkl", "rb"))[which] if which >= 0 else []
    combos = GRID if names else [("S", g, c, 0) for g, c in itertools.product((.004, .006, .0075), (.0015, .002, .0025))]
    L = [f"=== breakout + {', '.join(names) or 'nothing'}"]

    def go(cs, slip):
        with Pool(2, setup, (names, slip)) as p:
            return E.table(pd.DataFrame(sum(p.map(one, [(s, cs) for s in S24], chunksize=4), []), columns=E.COLS))
    t = go(combos, 0.0)
    ok = [c for c in combos if t.loc[("2 Step", c, 0)].fail <= 5 and t.loc[("2 Step", c, 0)].lost <= 5]
    if not ok:
        L.append("  no risk within the limits")
    else:
        c = max(ok, key=lambda c: t.loc[("2 Step", c, 0)].paid)
        for lab, z in (("", t), ("STRESS ", go([c], .15))):
            a, b = z.loc[("2 Step", c, 0)], z.loc[("2 Step", c, 1)]
            L.append(f"  {lab}gold ${c[1] * 1e5:.0f} crypto ${c[2] * 1e5:.0f} bots ${c[3] * 1e5:.0f} ({len(ok)} of {len(combos)} safe): passed {a.ok:.0f} / {b.ok:.0f}%, failed {a.fail:.0f} / {b.fail:.0f}%, {a.mo:.1f} / {b.mo:.1f} months | funded ${a.f12:,.0f} / ${b.f12:,.0f} a month, lost {a.flost:.0f} / {b.flost:.0f}% | first 24 months ${a.paid:,.0f} / ${b.paid:,.0f}")
    print("\n".join(L), flush=True)
    (OUT / f"prop{which}.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    team() if sys.argv[1] == "team" else prop(int(sys.argv[2]))
