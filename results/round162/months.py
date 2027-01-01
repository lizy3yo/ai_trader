"""Month tables (Manila month of the exit, $750 a trade): python results/round162/months.py SYM TF HOURS R"""
import sys, json, pickle; sys.path.insert(0, 'tools')
import numpy as np, pandas as pd, round162 as R
sym, tf, w, r = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
m = R.M(sym); g = R.book(R.hours(pickle.load(open(f'results/round162/{sym.lower()}.pkl', 'rb'))['res'][tf, 1.0], w), r)
t = pd.DatetimeIndex(m.t[g[f'x{r}'].to_numpy()]) + pd.Timedelta(hours=12); u = pd.DataFrame(dict(y=t.year, m=t.month, u=750*g[f'r{r}'].to_numpy()))
Y = range(int(u.y.min()), 2027); A, C = (u.pivot_table(index='y', columns='m', values='u', aggfunc=f).reindex(index=Y, columns=range(1, 13)).fillna(0).to_numpy() for f in ('sum', 'count'))
z = A[C > 0]; hold = (m.t[g[f'x{r}'].to_numpy()] - g.t.to_numpy()).astype('timedelta64[h]').astype(int)
print(json.dumps(dict(k=f'{sym} {tf} {w} {r}R', y0=Y[0], a=[[int(round(v)) for v in q] for q in A], c=[[int(v) for v in q] for q in C], up=int((z > 0).sum()), dn=int((z < 0).sum()), hold=float(np.median(hold)), last=str(g.t.iloc[-1])), separators=(',', ':')))
