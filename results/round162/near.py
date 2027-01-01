"""Neighbours and random entries for one market: python results/round162/near.py SYM TF HOURS R"""
import sys; sys.path.insert(0, 'tools')
import numpy as np, pandas as pd, round162 as R
sym, jobs = sys.argv[1], [a.split(',') for a in sys.argv[2:]]
m = R.M(sym); B = R.trend(m); P = [np.datetime64('2023-01-01'), np.datetime64('2025-01-01')]
def line(g, r):
    u = 750*g[f'r{r}'].to_numpy(); p = np.searchsorted(P, g.t.to_numpy(), 'right'); o = np.r_[0, np.cumsum(u)]; y = pd.Series(u).groupby(g.t.dt.year.to_numpy()).sum()
    return f"{len(u):4d} trades {100*(u>0).mean():3.0f}% ${u.sum():8,.0f} drop {(np.maximum.accumulate(o)-o).max():7,.0f} | {' / '.join(f'{u[p==k].sum():,.0f}' for k in range(3))} | years up {(y>0).sum()}/{len(y)}"
R.TF.update({'10m': 10, '20m': 20, '45m': 45, '2h': 120})
for tf, w, r in jobs:
    r = int(r); print(f'=== {sym} {tf} {w} {r}R')
    for pair in ((20, 50), (18, 45), (22, 55), (20, 45), (20, 55), (15, 50), (25, 50)):
        print(f'  EMA {pair}', line(R.book(R.hours(R.signals(m, B, R.TF[tf], pair, rr=(r,)), w), r), r))
    for t2 in {'15m': ('10m', '20m', '30m'), '1h': ('30m', '45m', '2h'), '4h': ('1h', '2h')}[tf]:
        print(f'  chart {t2}', line(R.book(R.hours(R.signals(m, B, R.TF[t2], rr=(r,)), w), r), r))
    T = R.hours(R.signals(m, B, R.TF[tf], rr=(r,)), w); n = len(R.book(T, r)); real = R.book(T, r)[f'r{r}'].sum(); share = (T.d > 0).mean()
    Q = R.hours(R.signals(m, B, R.TF[tf], pool=30000 if w == 'GOLD H' else 9000, rr=(r,)), w); rng = np.random.default_rng(1); v = Q[f'r{r}'].to_numpy(); L, S = np.flatnonzero(Q.d > 0), np.flatnonzero(Q.d < 0)
    a = round(n*share); z = np.array([v[rng.choice(L, a)].sum() + v[rng.choice(S, n - a)].sum() for _ in range(5000)])
    print(f'  random candles on the same side: average ${750*z.mean():,.0f}, as good as the real ${750*real:,.0f} in {100*(z>=real).mean():.2f}%')
