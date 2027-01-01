"""All versions in one table: python results/round162/read.py -> all.pkl, results.txt"""
import glob, pickle, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'tools')
import round162 as R
U, P = 750, [np.datetime64('2023-01-01'), np.datetime64('2025-01-01')]
def st(u, t, mo):
    p = np.searchsorted(P, t, 'right'); o = np.r_[0, np.cumsum(u)]
    dd = max((np.maximum.accumulate(o) - o).max(), 1); s = np.sort(u)
    return dict(n=len(u), win=100*(u > 0).mean(), usd=u.sum(), dd=dd, a=u[p == 0].sum(), b=u[p == 1].sum(), c=u[p == 2].sum(), per=100*u.sum()/mo/dd, no2=s[:-2].sum(), mon=u.sum()/mo)
rows, keep = [], {}
for f in sorted(glob.glob('results/round162/*.pkl')):
    z = pickle.load(open(f, 'rb'))
    if not isinstance(z, dict) or 'res' not in z or z['sym'][:4] in ('USDX', 'VIX-'): continue
    mo = (np.datetime64(z['end']) - np.datetime64(z['start'])).astype(int)/30.44 - 2
    for (tf, sx), T in z['res'].items():
        for w in (('ALL',) if z['row'] == 240 or tf == '4h' else ('GOLD H', 'ASIA', 'ALL')):
            for r in R.RR:
                g = R.book(R.hours(T, w), r)
                if not len(g): continue
                u, t = U*g[f'r{r}'].to_numpy(), g.t.to_numpy()
                rows.append(dict(sym=z['sym'], row=z['row'], tf=tf, h=w, r=r, sx=sx, cost=100*T.cost.median(), **st(u, t, mo)))
                if sx == 1: keep[z['sym'], tf, w, r] = (u, t, mo)
D = pd.DataFrame(rows); k = ['sym', 'tf', 'h', 'r']
A = D[D.sx == 1].merge(D[D.sx == 1.5][k + ['a', 'b', 'c', 'usd']], on=k, suffixes=('', '_x'))
A['money'] = (A.n >= 60) & (A[['a', 'b', 'c']] > 0).all(axis=1) & (A.per >= 5) & (A.no2 > 0)
A['ok'] = A.money & (A[['a_x', 'b_x', 'c_x']] > 0).all(axis=1)
pickle.dump((A, keep), open('results/round162/all.pkl', 'wb'))
pd.set_option('display.width', 250, 'display.max_rows', 500, 'display.max_columns', 40)
f = lambda x: x.round(0).astype({c: int for c in x.select_dtypes('float')}).to_string(index=False)
print(A.sym.nunique(), 'markets', len(A), 'versions', (A.usd > 0).sum(), 'make money', A.money.sum(), 'money marks', A.ok.sum(), 'also 1.5x spread')
print(f(A[A.ok].sort_values('per', ascending=False)))
print('\nClose: up in all periods, 40+ trades, per>=3, not ok'); q = A[(A.n >= 40) & (A[['a', 'b', 'c']] > 0).all(axis=1) & (A.per >= 3) & ~A.ok]; print(f(q.sort_values('per', ascending=False)))
B = A[(A.r == 5)]
print('\nBy chart, 5R: versions making money / all, average $ a trade, cost of the spread in % of the stop')
for tf in R.TF:
    for w in ('GOLD H', 'ASIA', 'ALL'):
        q = B[(B.tf == tf) & (B.h == w)]
        if len(q): print(tf, w, f"{(q.usd > 0).sum()} / {len(q)}, ${q.usd.sum()/q.n.sum():.0f}, spread {q.cost.median():.0f}%")
print('\n5R, best of hours per market and chart: total $ (GOLD H | ALL)')
for w in ('GOLD H', 'ALL'): print(w); print((B[B.h == w].pivot(index='sym', columns='tf', values='usd')/1000).reindex(columns=[c for c in R.TF if c in set(B.tf)]).round(0).to_string())
