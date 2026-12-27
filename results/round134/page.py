"""Round 134: data of the "gold 15m" tab on the Trade by hand page ($750 a trade): months, $100K exam, example trades. python results/round134/page.py"""
import json
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
import prop
R, X, Y, G0 = prop.R, prop.X, prop.Y, prop.G0
HERE = Path(__file__).resolve().parent
man = lambda t: str(pd.Timestamp(t).tz_localize("America/New_York").tz_convert("Asia/Manila"))[:16]


def cut(m, b, O, j, x, d, r):
    """Candles around one trade, in the page's format (as results/round132/page.py)."""
    i = int(np.searchsorted(b["end"], j)); at = b["atr"][i]; px = m.o[j] + (m.sp[j] if d > 0 else 0)
    dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at); bx = int(np.searchsorted(b["end"], x, "right"))
    f, s = d * b["E"][20], d * b["E"][50]; cr = i - int(np.argmax((f <= s)[:i + 1][::-1])) + 1; a0, a1 = max(cr - 6, i - 40, 0), min(bx + 5, b["nb"] - 1)
    return dict(d=int(d), R=round(float(r), 2), p=round(float(px), 1), sl=round(float(px - d * dist), 1), tp=round(float(px + 5 * d * dist), 1), cr=cr - a0, s=i - a0, o=bx - a0, tin=man(m.t[j]), tout=man(m.t[x]),
                c=[[round(float(v), 1) for v in (O[g], b["H"][g], b["L"][g], b["C"][g], b["E"][20][g], b["E"][50][g])] for g in range(a0, a1)])


if __name__ == "__main__":
    R.EX = [("5R", 5, None)]; t, F = R.load(("GOLD", "15m", "A", 1)); four, hours = F["4h 20 over 50"].to_numpy(), F["London or NY"].to_numpy(); d = R.book(t, "5R", four & hours)
    W = R.U.World("GOLD"); m, b = W.m, W.low("15m"); O = m.o[b["cut"]]
    def newest(rows, ok):
        """The most recent trade that fits on one chart and ended at its target or stop."""
        for j, x, s, r in list(zip(rows.j, rows["x 5R"], rows.d, rows["5R"]))[::-1]:
            if ok(s, r):
                e = cut(m, b, O, int(j), int(x), s, r)
                if 30 <= len(e["c"]) <= 80: return e
    won, lost = (lambda r: r > 4.8), (lambda r: -1.15 < r < -.95)
    ex = {"buy won": newest(d, lambda s, r: s > 0 and won(r)), "sell won": newest(d, lambda s, r: s < 0 and won(r)), "buy lost": newest(d, lambda s, r: s > 0 and lost(r)), "sell lost": newest(d, lambda s, r: s < 0 and lost(r)),
          "wrong hours": newest(t[four & ~hours].sort_values("j"), lambda s, r: lost(r)), "4h disagrees": newest(t[~four & hours].sort_values("j"), lambda s, r: lost(r))}
    z = prop.rows(); q = pd.DataFrame([(G0[v[2]], 750 * v[5]) for v in z], columns=["t", "usd"]).sort_values("t", kind="stable")
    p = q.pivot_table(index=q.t.dt.year, columns=q.t.dt.month, values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13))
    months = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in p.to_numpy()]; o = np.r_[0, q.usd.cumsum()]; run = best = 0
    for r in d["5R"]: run = run + 1 if r <= 0 else 0; best = max(best, run)
    with Pool(5, Y.init, (z,)) as pool: w = pd.DataFrame(pool.map(X.whole, [(s, (.0075, .0025)) for s in Y.START if s + 730 <= Y.ND], chunksize=30), columns="s c res mo paid how f fh".split())
    w["e"] = (w.s >= 2191).astype(int); exam = [[round(100 * (v.res == "pass").mean()), round(100 * v.res.str.startswith("fail").mean())] for _, v in w.groupby("e")]
    out = dict(months=months, n=len(d), wins=round(100 * (d["5R"] > 0).mean()), streak=best, drop=int(round((np.maximum.accumulate(o) - o).max())), exam=exam, ex=ex)
    (HERE / "page.json").write_text(json.dumps(out, default=float), encoding="utf-8")
    print({k: out[k] for k in ("n", "wins", "streak", "drop", "exam")}, [r[12] for r in months])
    for k, e in ex.items(): print(k, e and (e["tin"], e["tout"], e["d"], e["R"], e["p"], e["sl"], e["tp"], e["cr"], e["s"], e["o"], len(e["c"])))
