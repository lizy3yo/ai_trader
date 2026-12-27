"""Every mix of stops (one per market) on the by-hand set, original exits, plus the 15m / 5m / 1h triggers. Needs trades.pkl of `python tools/round124.py entry`."""
import itertools
from pathlib import Path
import numpy as np, pandas as pd
ST = ("ATR3", "ATR2", "WICK1", "WICK1-0.5", "WICK1-1", "BODY1", "BODY1-0.5", "BODY1-1"); MO = np.array([72, 24, 23]); H = Path(__file__).resolve().parent
T = pd.read_pickle(H / "trades.pkl"); T = T[(T.f == 0) & (T.x == 5)]
K = {k: g[["tout", "R", "per"]] for k, g in T.groupby(["sym", "s", "u"])}


def stat(gs):
    g = pd.concat(gs).sort_values("tout"); v = g.R.to_numpy() * 33; c = v.cumsum(); p = g.per.to_numpy(); dd = lambda c: (np.maximum.accumulate(np.r_[0, c])[1:] - c).max()  # noqa: E731
    l = (v <= 0).astype(int); run = max((sum(1 for _ in q) for k, q in itertools.groupby(l) if k), default=0)
    return dict(avg=v.sum() / 119, per=np.array([v[p == i].sum() for i in range(3)]) / MO, drop=dd(c), eff=[100 * v[p == i].sum() / MO[i] / dd(v[p == i].cumsum()) for i in range(3)], win=100 * (v > 0).mean(), run=run, n=len(v) / 119,
                b5=[(v[p == i].sum() - np.sort(v[p == i])[-5:].sum()) / MO[i] for i in range(3)])


def line(n, a):
    return f"{n:44} avg ${a['avg']:.0f} | {' / '.join(f'{x:+.0f}' for x in a['per'])} | drop ${a['drop']:,.0f} | per $100 of drop {100 * a['avg'] / a['drop']:.1f} (periods {' / '.join(f'{x:.0f}' for x in a['eff'])}) | win {a['win']:.0f}% | {a['run']} losses in a row | {a['n']:.1f} a month | without best 5 {' / '.join(f'{x:+.0f}' for x in a['b5'])}"


M = {(a, b, c): stat([K["GOLD", 2, a], K["BTCUSD", 9, b], K["ETHUSD", 9, c]]) for a, b, c in itertools.product(range(8), repeat=3)}
nm = lambda k: "gold " + ST[k[0]] + ", BTC " + ST[k[1]] + ", ETH " + ST[k[2]]  # noqa: E731
r = lambda f: sorted(M, key=f)  # noqa: E731
eff = lambda k: -M[k]["avg"] / M[k]["drop"]  # noqa: E731
out = ["same stop on all three"] + [line(ST[u], M[u, u, u]) for u in range(8)] + ["best mixes by money for the drop (all years, seen after)"] + [line(nm(k), M[k]) for k in r(eff)[:8]]
out += ["best mixes by money"] + [line(nm(k), M[k]) for k in r(lambda k: -M[k]["avg"])[:4]] + ["named: gold wick, BTC 2 ATR, ETH wick", line(nm((2, 1, 2)), M[2, 1, 2])]
bf = max(M, key=lambda k: M[k]["eff"][0]); out += ["honest check: the mix that was best in 2017-22 only, and how it did after, against 2 ATR", line(nm(bf), M[bf]), f"   rank of that mix after 2022 by $: {1 + sum(M[k]['per'][1:] @ MO[1:] > M[bf]['per'][1:] @ MO[1:] for k in M)} of 512; 2 ATR on all: {1 + sum(M[k]['per'][1:] @ MO[1:] > M[1, 1, 1]['per'][1:] @ MO[1:] for k in M)}; gold wick, BTC 2 ATR, ETH wick: {1 + sum(M[k]['per'][1:] @ MO[1:] > M[2, 1, 2]['per'][1:] @ MO[1:] for k in M)}; wick on all: {1 + sum(M[k]['per'][1:] @ MO[1:] > M[2, 2, 2]['per'][1:] @ MO[1:] for k in M)}"]
out += ["gold 1h as before (2 ATR) + crypto 4h breakout entered on a small chart"]
for s, t in ((10, "5m"), (11, "15m"), (12, "1h")):
    out += [line(f"crypto trigger {t}, stop {ST[u]}", stat([K["GOLD", 2, 1], K["BTCUSD", s, u], K["ETHUSD", s, u]])) for u in range(6)]
print("\n".join(out)); (H / "best_mix.txt").write_text("\n".join(out), encoding="utf-8")
