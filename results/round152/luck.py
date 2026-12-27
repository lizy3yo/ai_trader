"""Random entries (same side, year, hour and 4h trend; same stop in ATRs, same reward) and 1.5x spread for the versions that got through. python results/round152/luck.py SYM"""
import sys; from pathlib import Path; H = Path(__file__).resolve().parent; S = sys.argv[1]; sys.path.insert(0, str(H.parents[1] / "tools")); sys.path.insert(0, str(H))
import read as R, numpy as np, pandas as pd; import round152 as Z
m = (W := Z.U.World(S)).m; B4 = W.B4; hour = R.pd.DatetimeIndex(m.t).hour.to_numpy(); yr = pd.DatetimeIndex(m.t).year.to_numpy(); side = np.sign(B4["C"] - B4["E"][200]) * ((B4["C"] - B4["E"][200]) * (B4["E"][20] - B4["E"][50]) > 0); rng = np.random.default_rng(7); base = m.sp.copy()
O = pd.read_pickle(H / f"{S}_ver.pkl"); g = O[(O.kind != "NONE") & (O.n >= 100) & (O.p1 > 0) & (O.p2 > 0) & (O.p3 > 0) & (O.per >= 5)]
for _, v in g.iterrows():
    ix, k = R.pick(v); T = R.T.iloc[k]; mins, _, days = Z.TF[v.tf]; b = Z.U.bars(m, mins, max(1, mins // 3)); j0, at = b["end"][:-1], b["atr"][:-1]; tr = side[np.maximum(np.searchsorted(B4["end"], j0, "right") - 1, 0)]; jt = np.minimum(j0, m.n - 1); cell = yr[jt] * 100 + hour[jt]; pool = {}
    A = np.interp(T.j, j0, np.nan_to_num(at)); sd = (T.dist / A).to_numpy(); rr = T["q" + v.tg].to_numpy(); need = {"with": 1, "against": -1, "any": None}[v.trend]
    ok = np.isfinite(at) & (np.arange(len(j0)) > 300)
    def go(js, d, dist, r, px=None):
        p = (m.o[js] + (m.sp[js] if d > 0 else 0)) if px is None else px; return Z.Q.trade(m, js, p, d, dist, max(min(int(np.searchsorted(m.t, m.t[js] + np.timedelta64(days, "D"))), m.n - 1), js + 1), r, ("", None, None))
    tot, avg, per = [], [], []
    for s in range(150):
        rows = []
        for n, (d, y, h) in enumerate(zip(T.d, T.y, T.hr)):
            key = (d, y, h)
            if key not in pool: pool[key] = np.flatnonzero(ok & (cell == y * 100 + h) & ((tr == need * d) if need else True))
            if len(pool[key]): i = rng.choice(pool[key]); rows.append((int(j0[i]), d, sd[n] * at[i], rr[n]))
        rows.sort(); u, busy = [], -1
        for j, d, dist, r in rows:
            if j <= busy: continue
            a, busy = go(j, d, dist, r); u.append(750 * a)
        u = np.array(u); tot.append(u.sum()); avg.append(u.mean()); per.append(100 * u.sum() / R.months / max(R.dd(u), 1))
    m.sp[:] = 1.5 * base; c = []
    for t, r in zip(T.itertuples(), rr): p = t.px + (.5 * base[t.j] if t.d > 0 else 0); c.append(750 * go(t.j, t.d, t.dist, r, p)[0])
    m.sp[:] = base; u = T["u" + v.tg].to_numpy(); L = (T.d == 1).to_numpy(); y = pd.Series(u).groupby(T.y.to_numpy()).sum().round().astype(int)
    print(f"{S} {v.tf} {v.kind} {v.ent} {v.stp} {v.trend} {v.hours} {v.tg} rr>={v.rr}: {v.n} trades {v.win:.0f}% ${v.total:,.0f} drop {v['drop']:,.0f} per {v.per:.1f} t {u.mean() / u.std() * len(u) ** .5:.1f} | beats random: total {np.mean(u.sum() > np.array(tot)):.0%}, average {np.mean(u.mean() > np.array(avg)):.0%}, per drop {np.mean(v.per > np.array(per)):.0%}; random makes ${np.mean(tot):,.0f} (${np.mean(avg):.0f} a trade) | 1.5x spread ${sum(c):,.0f} | buys {L.sum()} ${u[L].sum():,.0f}, sells {(~L).sum()} ${u[~L].sum():,.0f} | {y.to_dict()}", flush=True)
