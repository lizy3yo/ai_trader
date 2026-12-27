"""Round 136: data of the "gold 15m" tab on the Trade by hand page ($750 a trade), new entry rule (close beyond the pullback candle), 4pm to 10:45pm Manila. python results/round136/page.py"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "results/round134")]
import round136 as Z
import prop, page as P4
E, X, Y, G0 = Z.E, prop.X, prop.Y, prop.G0


def table():
    """The trades in round 134's column names."""
    with Pool(2) as p: t, s = E.gather(p.map(Z.job, [("GOLD", "15m", k, 1) for k in range(2)]))["GOLD", "15m", 1]
    v = t.iloc[s["Z", "CLOSE"]].rename(columns={"x5": "x 5R", "r5": "5R"}); h = pd.DatetimeIndex(v.tin).hour; W = E.U.World("GOLD"); b, B4 = W.low("15m"), W.B4
    k4 = b["k4"][v.i]; return W, v.assign(four=v.d.to_numpy() * (B4["E"][20][k4] - B4["E"][50][k4]) > 0, hours=(h >= 3) & (h < 10))


if __name__ == "__main__":
    W, t = table(); m, b = W.m, W.low("15m"); O = m.o[b["cut"]]; q = t[t.four & t.hours].sort_values("j"); keep, busy = [], -1
    for n, (j, x) in enumerate(zip(q.j, q["x 5R"])):
        if j > busy: keep.append(n); busy = x
    d = q.iloc[keep]

    def newest(rows, ok):
        for j, x, s, r in list(zip(rows.j, rows["x 5R"], rows.d, rows["5R"]))[::-1]:
            if ok(s, r):
                e = P4.cut(m, b, O, int(j), int(x), s, r)
                if 30 <= len(e["c"]) <= 80: return e
    won, lost = (lambda r: r > 4.8), (lambda r: -1.15 < r < -.95)
    ex = {"buy won": newest(d, lambda s, r: s > 0 and won(r)), "sell won": newest(d, lambda s, r: s < 0 and won(r)), "buy lost": newest(d, lambda s, r: s > 0 and lost(r)), "sell lost": newest(d, lambda s, r: s < 0 and lost(r)),
          "wrong hours": newest(t[t.four & ~t.hours].sort_values("j"), lambda s, r: lost(r)), "4h disagrees": newest(t[~t.four & t.hours].sort_values("j"), lambda s, r: lost(r))}
    prop.R.load = lambda a: (d.reset_index(drop=True), {"4h 20 over 50": pd.Series(True, range(len(d))), "London or NY": pd.Series(True, range(len(d)))}); prop.R.book = lambda t_, way, ok: t_
    z = prop.rows(); u = pd.DataFrame([(G0[v[2]], 750 * v[5]) for v in z], columns=["t", "usd"]).sort_values("t", kind="stable")
    p = u.pivot_table(index=u.t.dt.year, columns=u.t.dt.month, values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13))
    months = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in p.to_numpy()]; o = np.r_[0, u.usd.cumsum()]; run = best = 0
    for r in d["5R"]: run = run + 1 if r <= 0 else 0; best = max(best, run)
    with Pool(5, Y.init, (z,)) as pool: w = pd.DataFrame(pool.map(X.whole, [(s, (.0075, .0025)) for s in Y.START if s + 730 <= Y.ND], chunksize=30), columns="s c res mo paid how f fh".split())
    w["e"] = (w.s >= 2191).astype(int); exam = [[round(100 * (v.res == "pass").mean()), round(100 * v.res.str.startswith("fail").mean())] for _, v in w.groupby("e")]
    out = dict(months=months, n=len(d), wins=round(100 * (d["5R"] > 0).mean()), streak=best, drop=int(round((np.maximum.accumulate(o) - o).max())), exam=exam, ex=ex)
    Path(__file__).with_name("page.json").write_text(json.dumps(out, default=float), encoding="utf-8")
    print({k: out[k] for k in ("n", "wins", "streak", "drop", "exam")}, [r[12] for r in months])
    for k, e in ex.items(): print(k, e and (e["tin"], e["tout"], e["d"], e["R"], e["p"], e["sl"], e["tp"]))
