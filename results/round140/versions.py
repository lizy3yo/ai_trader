"""Round 140 B, C, D: 96 versions on gold 15m, with the neighbour charts and the luck check. python results/round140/versions.py [SYM]"""
import itertools, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round140 as Z
SYM = sys.argv[1] if len(sys.argv) > 1 else "GOLD"; D = pickle.load(open(H / f"{SYM}.pkl", "rb")); rng = np.random.default_rng(2); MON = np.array(Z.R.MON); L, rows, res = [], [], {}
per = lambda b: np.searchsorted(Z.R.PD, b.tin.to_numpy(), "right") - 1
drop = lambda r: (lambda o: (np.maximum.accumulate(o) - o).max())(np.r_[0, np.cumsum(r)])
for v, e, w in itertools.product(Z.VER, Z.EXITS, Z.WIN):
    k = " ".join(map(str, v)); out = {}
    for tf in Z.TF: t = D[tf][0]; b = Z.book(t, t[k] & Z.hours(t, w), e); out[tf] = (33 * b[f"r {e}"].to_numpy(), per(b))
    r, p = out["15m"]; m = np.array([r[p == q].sum() for q in range(3)]) / MON; nb = np.array([sum(out[tf][0][out[tf][1] == q].sum() for tf in ("10m", "20m", "30m")) for q in range(3)]) / MON / 3
    res[k, e, w] = r, p; rows.append(dict(ver=k, exit=e, hours=w, n=len(r), win=100 * (r > 0).mean(), a=m[0], b=m[1], c=m[2], avg=r.sum() / 119, drop=drop(r), t=r.mean() / r.std() * len(r) ** .5, t1=(lambda q: q.mean() / q.std() * len(q) ** .5)(r[p == 0]), na=nb[0], nb=nb[1], nc=nb[2], navg=sum(out[tf][0].sum() for tf in ("10m", "20m", "30m")) / 357))
T = pd.DataFrame(rows); T["mpd"] = 100 * T.avg / T["drop"]; base = T[(T.ver == Z.BASE) & (T.exit == "5R") & (T.hours == "3-10")].iloc[0]
T["ok3"] = T[["a", "b", "c"]].min(axis=1) > 0; T["nok"] = T[["na", "nb", "nc"]].min(axis=1) > 0
f = lambda q: f"{q.ver:14s} {q.exit:7s} {q.hours:8s} {q.n:5d} trades ({q.n / 119:4.1f} a month) {q.win:3.0f}% | $ a month {q.a:4.0f} / {q.b:4.0f} / {q.c:4.0f} avg {q.avg:5.1f} | drop {q['drop']:6,.0f} | $ per $100 drop {q.mpd:4.1f} | t {q.t:4.1f} | other charts {q.na:4.0f} / {q.nb:4.0f} / {q.nc:4.0f} avg {q.navg:5.1f}"
L += [f"{SYM} 15m, $33 a trade", "base: " + f(base), f"make money in every period: {T.ok3.sum()} of 96, on the other charts too: {(T.ok3 & T.nok).sum()}", "--- more money a month than the base, all periods up, money per drop at least the base's"]
g = T[T.ok3 & (T.avg > base.avg) & (T.mpd >= base.mpd)].sort_values("avg", ascending=False); L += [f(q) for _, q in g.iterrows()]
L.append("--- all versions that make money in every period, by money per drop"); L += [f(q) for _, q in T[T.ok3].sort_values("mpd", ascending=False).head(25).iterrows()]
L.append("--- most money a month"); L += [f(q) for _, q in T.sort_values("avg", ascending=False).head(12).iterrows()]
L.append("--- 5R, 3-10, the 8 entry versions"); L += [f(q) for _, q in T[(T.exit == "5R") & (T.hours == "3-10")].iterrows()]
L.append("--- base entry, 3-10, the 4 exits"); L += [f(q) for _, q in T[(T.ver == Z.BASE) & (T.hours == "3-10")].iterrows()]
L.append("--- honest pick, best t on 2017-22 alone: " + f(T.sort_values("t1", ascending=False).iloc[0]))
L.append(f"average of all 96: ${T.avg.mean():.1f} a month, other charts ${T.navg.mean():.1f}")
print("\n".join(L)); (H / f"versions{'' if SYM == 'GOLD' else ' ' + SYM}.txt").write_text("\n".join(L), encoding="utf-8"); T.to_pickle(H / f"versions {SYM}.pkl")
