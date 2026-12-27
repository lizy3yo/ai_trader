"""How many versions look this good by luck alone? Every version's average is set to zero, then whole weeks get a random sign (the same for all versions). python results/round152/chance.py SYM"""
import sys; import read as R, numpy as np, pandas as pd
S = sys.argv[1]; O = pd.read_pickle(R.H / f"{S}_ver.pkl"); O = O[(O.kind != "NONE") & (O.n >= 100)].reset_index(drop=True); wk = ((R.T.t - pd.Timestamp("2015-01-05")).dt.days // 7).to_numpy(); nw = wk.max() + 1; M = np.zeros((len(O), nw), np.float32)
yr = (pd.Timestamp("2015-01-05") + pd.to_timedelta(np.arange(nw) * 7, unit="D")).year.to_numpy(); P = [yr < 2023, (yr == 2023) | (yr == 2024), yr >= 2025]
for a, v in enumerate(O.to_dict("records")): _, k = R.pick(v); u = R.T["u" + v["tg"]].to_numpy()[k]; np.add.at(M[a], wk[k], u - u.mean())
def stat(X, tot): c = np.cumsum(X, 1); d = np.maximum((np.maximum.accumulate(np.maximum(c, 0), 1) - c).max(1), 1); return 100 * tot / R.months / d
rng = np.random.default_rng(9); cnt, best, tm = [], [], []; sd = np.sqrt((M ** 2).sum(1)); treal = (O.total / sd).max()
for _ in range(200):
    X = M * rng.choice([-1, 1], nw).astype(np.float32); t = X.sum(1); p = stat(X, t); ok = np.all([X[:, q].sum(1) > 0 for q in P], 0) & (p >= 5); cnt.append(ok.sum()); best.append(np.where(ok, p, 0).max()); tm.append((t / sd).max())
g = O[(O.p1 > 0) & (O.p2 > 0) & (O.p3 > 0) & (O.per >= 5)]; cnt, best, tm = map(np.array, (cnt, best, tm))
print(f"{S}: {len(O)} versions, {len(g)} really get through; by luck alone on average {cnt.mean():.1f}, at least as many in {np.mean(cnt >= len(g)):.0%} of worlds, at least one in {np.mean(cnt > 0):.0%}; best per $100 real {g.per.max():.1f}, luck as good in {np.mean(best >= g.per.max()):.0%}; strongest result as strong by luck in {np.mean(tm >= treal):.0%}")
