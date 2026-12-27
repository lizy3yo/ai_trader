"""Round 154: how often the strongest version of the whole search is as strong by luck. python results/round154/luck.py"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import read as R, numpy as np, pandas as pd
w0 = pd.Timestamp("2015-01-05"); wk = {k: ((R.T[k].t - w0).dt.days // 7).to_numpy() for k in R.TFS}; M, t = [], []
for v, k, u, y in R.versions(100): M.append(np.bincount(wk[v["tf"]][k], u - u.mean(), 640).astype(np.float32)); t.append(u.sum() / u.std() / len(u) ** .5)
M = np.array(M); sd = np.sqrt((M ** 2).sum(1)); rng = np.random.default_rng(9); o = np.array([(M @ rng.choice(np.array([-1, 1], np.float32), 640) / sd).max() for _ in range(1000)]); print(f"{len(M)} versions, strongest t {max(t):.2f}; as strong by luck {np.mean(o >= max(t)):.0%} (1.5R version, t 3.39: {np.mean(o >= 3.39):.0%})")
