"""Round 132: data of the "your rule" tab on the Trade by hand page (gold 1h, $750 a trade): months, $100K exam, example trades. python results/round132/page.py"""
import json, pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round132 as T
X = T.X


def cut(r):
    """Candles around one trade, as round 130 saves them."""
    W = X.U.World("GOLD"); m, b = W.m, W.low("1h"); O, d = m.o[b["cut"]], int(r["d"])
    j = int(np.searchsorted(m.t, np.datetime64(r["tin"]))); i = int(np.searchsorted(b["end"], j)); x = int(np.searchsorted(m.t, np.datetime64(r["tout"])))
    px = m.o[j] + (m.sp[j] if d > 0 else 0); at = b["atr"][i]; dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
    bx = int(np.searchsorted(b["end"], x, "right")); f, s = d * b["E"][20], d * b["E"][50]; cr = i - int(np.argmax((f <= s)[:i + 1][::-1])) + 1
    a0, a1 = max(cr - 6, i - 30, 0), min(bx + 5, b["nb"] - 1); man = lambda t: str(pd.Timestamp(t).tz_localize("America/New_York").tz_convert("Asia/Manila"))[:16]
    return dict(d=d, R=round(float(r["R"]), 2), p=round(px, 1), sl=round(px - d * dist, 1), tp=round(px + 5 * d * dist, 1), cr=cr - a0, s=i - a0, o=bx - a0, tin=man(m.t[j]), tout=man(m.t[x]),
                c=[[round(float(z), 1) for z in (O[g], b["H"][g], b["L"][g], b["C"][g], b["E"][20][g], b["E"][50][g])] for g in range(a0, a1)])


if __name__ == "__main__":
    rows, ex = pickle.load(open(T.OUT / "trades.pkl", "rb"))["GOLD", "1h"]["ONE"][0]["P"], pickle.load(open(T.OUT / "trades.pkl", "rb"))["GOLD", "1h"]["ONE"][1]
    same = cut(next(r for r in rows if r["d"] > 0 and str(r["tin"])[:10] == "2026-01-19")); old = next(e for e in ex if e["tin"] == same["tin"])
    assert all(abs(float(same[k]) - float(old[k])) < .11 for k in ("p", "sl", "tp", "R")), (same, old)
    w = [cut(r) for r in sorted(rows, key=lambda r: r["tin"]) if r["d"] < 0 and r["R"] > 4]; print("sells won:", [(e["tin"], e["tout"], e["R"], len(e["c"]), e["cr"]) for e in w])
    ex = ex + [e for e in w if len(e["c"]) <= 75][-1:]
    d = pd.DataFrame([dict(tin=r["tin"], tout=r["tout"], d=r["d"], R=r["R"], t=X.R.G0[r["z"][2]], usd=750 * r["z"][5]) for r in rows]).sort_values("tout")
    t = d.pivot_table(index=d.t.dt.year, columns=d.t.dt.month, values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13))
    months = [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in t.to_numpy()]
    o = np.r_[0, d.usd.cumsum()]; run = best = 0
    for r in d.R: run = run + 1 if r <= 0 else 0; best = max(best, run)
    S24 = [s for s in X.R.START if s + 730 <= X.R.ND]; z = sorted((r["z"] for r in rows), key=lambda q: q[1]); C = [(k, .0025) for k in (.0075, .01)]
    with Pool(5, X.R.init, (z,)) as p: w = pd.DataFrame(p.map(X.whole, [(s, c) for s in S24 for c in C], chunksize=30), columns="s c res mo paid how f fh".split())
    w["e"] = (w.s >= 2191).astype(int)
    exam = {f"{k[0][0] * 1e5:.0f} {k[1]}": [round(100 * (v.res == "pass").mean()), round(100 * v.res.str.startswith("fail").mean()), None if not (v.res == "pass").any() else round(float(v.mo[v.res == "pass"].median()), 1)] for k, v in w.groupby(["c", "e"])}
    json.dump(json.loads(json.dumps(dict(months=months, n=len(d), wins=round(100 * (d.R > 0).mean()), streak=best, drop=int(round((np.maximum.accumulate(o) - o).max())), exam=exam, ex=ex), default=float)), open(T.OUT / "page.json", "w"))
    print("n", len(d), "total", round(d.usd.sum()), "drop", round((np.maximum.accumulate(o) - o).max()), "streak", best, "months with a trade", t.notna().sum().sum(), "exam passed/failed/months", exam); print(t.sum(axis=1).round().to_dict())
    for e in ex: print(e["tin"], e["tout"], e["d"], round(float(e["R"]), 2), float(e["p"]), float(e["sl"]), float(e["tp"]), len(e["c"]))
