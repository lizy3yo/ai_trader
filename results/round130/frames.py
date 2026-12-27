"""Round 130 follow-up: the 20/50 pullback with the entry on 5m, 15m, 30m and 1h: dollars, months, $100K exam and example trades."""
import json, pickle, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round130 as X
RISK = {"GOLD": 750, "BTCUSD": 250, "ETHUSD": 250}; TF = ["5m", "15m", "30m", "1h"]
if __name__ == "__main__":
    with Pool(5) as p: got = p.map(X.job, [(s, t) for t in TF for s in RISK], chunksize=1)
    S24 = [s for s in X.R.START if s + 730 <= X.R.ND]; J, L = {}, []
    for n, tf in enumerate(TF):
        g3 = got[3 * n:3 * n + 3]; rows = [r for g in g3 for r in g[1]["P", False]]
        d = pd.DataFrame([dict(sym=r["sym"], tin=r["tin"], tout=r["tout"], d=r["d"], R=r["R"], t=X.R.G0[r["z"][2]], usd=r["z"][5] * RISK[r["sym"]]) for r in rows]).sort_values("tout")
        def tab(q):
            t = q.pivot_table(index=q.t.dt.year, columns=q.t.dt.month, values="usd", aggfunc="sum").reindex(index=range(2017, 2027), columns=range(1, 13)); return t, [[None if np.isnan(v) else int(round(v)) for v in r] + [int(round(np.nansum(r)))] for r in t.to_numpy()]
        T, m = tab(d); z = T.fillna(0).to_numpy().ravel()[:119]; months = {"Y": m, **{s[0]: tab(q)[1] for s, q in d.groupby("sym")}}
        o = np.r_[0, d.sort_values("t").usd.cumsum()]; drop = (np.maximum.accumulate(o) - o).max(); run = best = 0
        for r in d.R: run = run + 1 if r <= 0 else 0; best = max(best, run)
        per = lambda q: " / ".join(f"{33 * q[(q.tin >= a) & (q.tin < b)].R.sum() / k:.0f}" for a, b, k in (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2027", 23)))
        t = sorted((r["z"] for r in rows), key=lambda q: q[1])
        with Pool(6, X.R.init, (t,)) as p: w = pd.DataFrame(p.map(X.whole, [(s, c) for s in S24 for c in X.GRID["P"]], chunksize=45), columns="s c res mo paid how f fh".split())
        w["e"] = (w.s >= 2191).astype(int); q = {k: ((v.res == "pass").mean() * 100, v.res.str.startswith("fail").mean() * 100) for k, v in w.groupby(["c", "e"])}
        now, safe = [q[(.0075, .0025), e] for e in (0, 1)], [c for c in X.GRID["P"] if q[c, 0][1] <= 5]; top = max(safe, key=lambda c: q[c, 0][0]) if safe else None
        L += [f"=== {tf}: {len(d)} trades ({len(d) / 119:.1f} a month), wins {100 * (d.R > 0).mean():.0f}%, losses in a row {best} | $750 / $250: total {z.sum():,.0f}, average {z.mean():,.0f}, middle {np.median(z):,.0f}, up {(z > 0).sum()} down {(z < 0).sum()}, worst drop {drop:,.0f}, best 3 months {np.sort(z)[-3:].sum():,.0f}",
              f"    $33 a trade, $ a month: all {per(d)} | " + " | ".join(f"{s} {per(v)} (n {len(v)}, wins {100 * (v.R > 0).mean():.0f}%, total at risk {v.usd.sum():,.0f})" for s, v in d.groupby("sym")),
              f"    exam at $750 / $250: passed {now[0][0]:.0f} / {now[1][0]:.0f}%, failed {now[0][1]:.0f} / {now[1][1]:.0f}% | best with failed <= 5% early: {top} passed " + (f"{q[top, 0][0]:.0f} / {q[top, 1][0]:.0f}%, failed {q[top, 0][1]:.0f} / {q[top, 1][1]:.0f}%" if top else "none")]
        ex = sorted((e for g in g3 for e in g[2]), key=lambda e: e["tin"]); pick = [next((e for e in ex[::-1] if f(e)), None) for f in (lambda e: e["R"] > 4, lambda e: -1.1 < e["R"] < -.95)]
        J[tf] = dict(months=months, n=len(d), wins=round(100 * (d.R > 0).mean()), streak=best, drop=int(round(drop)), passed=[round(v[0]) for v in now], failed=[round(v[1]) for v in now], top=top, topq=[[round(x) for x in q[top, e]] for e in (0, 1)] if top else None,
                     ex=[json.loads(json.dumps(e, default=float)) if e else None for e in pick])
    print("\n".join(L)); Path(__file__).with_suffix(".txt").write_text("\n".join(L), encoding="utf-8"); json.dump(J, open(Path(__file__).with_suffix(".json"), "w"))
    print("1h months equal the earlier table:", J["1h"]["months"] == json.load(open(Path(__file__).with_name("months750.json"))))
    for k, v in J.items(): print(k, [(e["tin"], e["tout"], e["d"], e["R"], e["p"], e["sl"], e["tp"], len(e["c"])) if e else None for e in v["ex"]])
