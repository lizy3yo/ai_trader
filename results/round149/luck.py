"""How often does the best of the 512 Nasdaq TJR readings look this good with no edge? Random sign per day on the demeaned results, same sign for all versions."""
import pickle, json; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; T = pickle.load(open(H / "tjr2_US100Cash.pkl", "rb")); T = T[T["read"].str.len() > 3]; T["d"] = T.t // 1440; D = np.unique(T.d); X = []; rng = np.random.default_rng(3)
for (r, g), u in T.groupby(["read", "target"]):
    for tr in (0, 1):
        v = u[u.trend] if tr else u; x = np.zeros(len(D), np.float32)
        if len(v) > 29: x[np.searchsorted(D, v.d)] = v.R - v.R.mean(); X.append((x / (v.R.std() * len(v) ** .5), v.R.mean() / v.R.std() * len(v) ** .5))
A = np.array([x[0] for x in X]); best = max(x[1] for x in X); M = np.concatenate([(A @ rng.choice([-1., 1.], (len(D), 500)).astype(np.float32)).max(0) for _ in range(8)])
print(len(X), "versions, best t", round(best, 2), "| no-edge best: middle", round(np.median(M), 2), "95% limit", round(np.quantile(M, .95), 2), "| at least as good by luck", f"{(M >= best).mean():.0%}")
u = T[(T["read"] == str((False, 480, False, 1, True, False))) & (T.target == "1.33R") & T.trend]; t = pd.DatetimeIndex(u.ny); g = pd.DataFrame(dict(y=t.year, m=t.month, u=750 * u.R.to_numpy())); pv = lambda f: g.pivot_table(index="y", columns="m", values="u", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).fillna(0).to_numpy()
M, C = pv("sum"), pv("count"); M = [[int(round(x)) for x in r] + [int(round(r.sum()))] for r in M]; C = [[int(x) for x in r] + [int(r.sum())] for r in C]; z = [(M[i][k], 2015 + i, k + 1) for i in range(12) for k in range(12) if C[i][k]]; Y = [(M[i][12], 2015 + i) for i in range(12) if C[i][12]]
print("best", max(z), "worst", min(z), "best yr", max(Y), "worst yr", min(Y), "neg", sum(y[0] < 0 for y in Y), "of", len(Y), "|", len(u), round(100 * (u.R > 0).mean())); print(json.dumps([M, C], separators=(",", ":")))
T = pickle.load(open(H / "tjr2_US100Cash.pkl", "rb")); q = T[(T.ny >= "2026-01-01") & (T.ny < "2026-06-01")]
for r in "ABCDEF": v = q[(q["read"] == r) & (q.target == "draws")]; print("Jan-May 2026 Nasdaq", r, len(v), "trades", f"{(v.R > 0).mean():.0%}", round(750 * v.R.sum()))
