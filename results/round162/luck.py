"""How often does a search this wide find one as good with no edge? python results/round162/luck.py SEED -> prints counts"""
import pickle, sys, numpy as np, pandas as pd
seed = int(sys.argv[1]); N = 60
A, K = pickle.load(open('results/round162/all.pkl', 'rb')); P = [np.datetime64('2023-01-01'), np.datetime64('2025-01-01')]
V = []
for k, (u, t, mo) in K.items():
    if len(u) >= 60:
        q = t.astype('datetime64[M]').astype(int)//3; V.append((k, (u - u.mean()), q, np.searchsorted(P, t, 'right'), mo))
rng = np.random.default_rng(seed); out = []
for _ in range(N):
    s = rng.choice([-1., 1.], 600); c = 0; b = 0.; mx = 0.
    for k, u, q, p, mo in V:
        x = u*s[q - 120]
        if x.sum() <= 0 or min(np.bincount(p, x, 3)) <= 0: continue
        o = np.r_[0, np.cumsum(x)]; dd = (np.maximum.accumulate(o) - o).max(); per = 100*x.sum()/mo/max(dd, 1)
        if per >= 5 and x.sum() - np.sort(x)[-2:].sum() > 0: c += 1; b = max(b, per); mx = max(mx, x.sum())
    out.append((c, b, mx))
print(len(V), out)
