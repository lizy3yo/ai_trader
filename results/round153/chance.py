"""How many of the gold versions get through by luck? Edge set to zero, whole weeks with random signs, same signs for all versions. python results/round153/chance.py"""
import sys; sys.argv = ["x", "GOLD"] if len(sys.argv) < 2 else sys.argv; import read as R, numpy as np, pandas as pd
own = R.B["L:EMA 20/50"]; wk = ((R.T.t - pd.Timestamp("2015-01-05")).dt.days // 7).to_numpy(); nw = wk.max() + 1; yr = (pd.Timestamp("2015-01-05") + pd.to_timedelta(np.arange(nw) * 7, unit="D")).year.to_numpy(); P = [yr < 2023, (yr == 2023) | (yr == 2024), yr >= 2025]
M, real, dif, t = [], [], [], []
for v, g in R.versions(100):
    u = R.Uu[v["tp"]][g]; w = np.bincount(wk[g], u - u.mean(), nw).astype(np.float32); M.append(w); y = R.Y[g]; tot = u.sum(); per = 100 * tot / R.months / max(R.dd(u), 1); real.append((per if min(u[y < 2023].sum(), u[(y >= 2023) & (y < 2025)].sum(), u[y >= 2025].sum()) > 0 else 0)); dif.append(own[g].mean() < .5); t.append(tot / max(u.std() * len(u) ** .5, 1))
M, real, dif, t = np.array(M), np.array(real), np.array(dif), np.array(t); sd = np.sqrt((M ** 2).sum(1)); rng = np.random.default_rng(11); out = []
for _ in range(120):
    s = rng.choice(np.array([-1, 1], np.float32), nw); per = np.zeros(len(M), np.float32); tt = np.zeros(len(M), np.float32)
    for a in range(0, len(M), 8000):
        X = M[a:a + 8000] * s; c = np.cumsum(X, 1); d = np.maximum((np.maximum.accumulate(np.maximum(c, 0), 1) - c).max(1), 1); tot = c[:, -1]; ok = np.all([X[:, q].sum(1) > 0 for q in P], 0); per[a:a + 8000] = np.where(ok, 100 * tot / R.months / d, 0); tt[a:a + 8000] = tot / sd[a:a + 8000]
    out.append(((per >= 5).sum(), per.max(), tt.max(), ((per >= 5) & dif).sum(), per[dif].max(), tt[dif].max()))
o = np.array(out); n, nd = (real >= 5).sum(), ((real >= 5) & dif).sum()
print(f"{len(M)} versions with 100+ trades: {n} get through, luck gives {o[:, 0].mean():.0f} on average (middle {np.median(o[:, 0]):.0f}), as many in {np.mean(o[:, 0] >= n):.0%} of worlds; best per $100 {real.max():.1f}, as good by luck {np.mean(o[:, 1] >= real.max()):.0%}; strongest t {t.max():.1f}, by luck {np.mean(o[:, 2] >= t.max()):.0%}")
print(f"not mostly 20/50 trades ({dif.sum()}): {nd} get through, luck gives {o[:, 3].mean():.0f} (middle {np.median(o[:, 3]):.0f}), as many in {np.mean(o[:, 3] >= nd):.0%}; best {real[dif].max():.1f}, by luck {np.mean(o[:, 4] >= real[dif].max()):.0%}; strongest t {t[dif].max():.1f}, by luck {np.mean(o[:, 5] >= t[dif].max()):.0%}")
