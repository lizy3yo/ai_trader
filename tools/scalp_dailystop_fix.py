"""Round 5 timing fix: re-score the 241 G1+G2 survivors (all pooled "ALL" setups) with real exit times, so the daily
target / max loss only reacts to trades that have CLOSED (the first pass assumed each trade's result was known before the
next entry, which is look-ahead when trades on several markets are open at once).

  python tools/scalp_dailystop_fix.py   -> results/scalp5/fixed.txt
"""
from __future__ import annotations

import heapq
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.scalp_search as S             # noqa: E402
from tools.scalp_search3 import RR, EX, BB  # noqa: E402
from tools.scalp_dailystop import GATES, tday, P   # noqa: E402

OUT = ROOT / "results/scalp5"


def paths_x(M, sig5, dirs, xend_min, Sd, grid):
    o, h, l, c, sp = M["o"], M["h"], M["l"], M["c"], M["sp"]
    nmin, st5 = len(o), M["start5"]
    R = {g: np.full(len(sig5), np.nan) for g in grid}
    X = {g: np.full(len(sig5), -1) for g in grid}
    ent = np.full(len(sig5), -1)
    for n, (i, d, xe, s) in enumerate(zip(sig5, dirs, xend_min, Sd)):
        if i + 1 >= len(st5) or not np.isfinite(s) or s <= 0:
            continue
        e = st5[i + 1]
        x = min(int(xe), int(M["flat_idx"][e]), nmin - 1)
        if x < e:
            continue
        if d > 0:
            px = o[e] + sp[e]
            adv = np.maximum.accumulate(px - l[e:x + 1])
            fav = np.maximum.accumulate(h[e:x + 1] - px)
            last = c[x] - px
        else:
            px = o[e]
            adv = np.maximum.accumulate(h[e:x + 1] + sp[e:x + 1] - px)
            fav = np.maximum.accumulate(px - l[e:x + 1] - sp[e:x + 1])
            last = px - (c[x] + sp[x])
        ent[n] = e
        for g in grid:
            km, tm = g
            stop = km * s
            js = np.searchsorted(adv, stop, side="left")
            jt = np.searchsorted(fav, tm * stop, side="left") if tm else 10 ** 9
            if js < len(adv) and js <= jt:
                R[g][n], X[g][n] = -1.0, e + js
            elif tm and jt < len(fav):
                R[g][n], X[g][n] = tm, e + jt
            else:
                R[g][n], X[g][n] = last / stop, x
    return R, X, ent


def gen(args):
    sym, tf, wanted = args          # wanted: set of (fam, par, grid_str)
    M = S.load(sym, tf)
    rows = []
    for fam, par, idx, dirs, Sd, xend, grid in S.families(M, RR, EX, BB):
        if len(idx) == 0 or not any(w[0] == fam and w[1] == par for w in wanted):
            continue
        ratio = M["sp_bar"][idx] / M["atr5"][idx]
        if grid and grid[0][0] == "own":
            tms = grid[0][1]
            Rv, Xv, ent = np.full(len(idx), np.nan), np.full(len(idx), -1), np.full(len(idx), -1)
            for k, (i, d, xe, s, tm) in enumerate(zip(idx, dirs, xend, Sd, tms)):
                r, x, e = paths_x(M, [i], [d], [xe], [s], [(1.0, float(tm))])
                Rv[k], Xv[k], ent[k] = list(r.values())[0][0], list(x.values())[0][0], e[0]
            Rd, Xd = {("own",): Rv}, {("own",): Xv}
        else:
            Rd, Xd, ent = paths_x(M, idx, dirs, xend, Sd, grid)
        for g in Rd:
            if (fam, par, str(g)) not in wanted:
                continue
            ok = (ent >= 0) & np.isfinite(Rd[g])
            rows.append({"key": (fam, par, str(g), tf), "ent": M["t"][ent[ok]], "exit": M["t"][Xd[g][ok]],
                         "dir": np.asarray(dirs)[ok], "R": Rd[g][ok], "ratio": ratio[ok], "sym": sym})
    print(f"{sym} {tf}m: {len(rows)} lists", flush=True)
    return rows


def realtime(ent, ex, R, T, L):
    """Daily stop that only sees CLOSED trades. Inputs sorted by entry time."""
    day = tday(ent)
    keep = np.zeros(len(R), bool)
    heap, cur, realized, blocked_from = [], None, 0.0, None
    for n in range(len(R)):
        if day[n] != cur:
            cur, heap, realized, blocked_from = day[n], [], 0.0, None
        while heap and heap[0][0] <= ent[n]:
            xt, r = heapq.heappop(heap)
            realized += r
            if blocked_from is None and (realized >= T or realized <= -L):
                blocked_from = xt
        if blocked_from is not None and ent[n] >= blocked_from:
            continue
        keep[n] = True
        heapq.heappush(heap, (ex[n], R[n]))
    return keep


def full(day_dates, R, period):
    a, b = P[period]
    yr = day_dates.astype("datetime64[Y]").astype(int) + 1970
    m = (yr >= a) & (yr < b)
    if m.sum() < 20:
        return {"n": int(m.sum())}
    return S.stats(R[m], day_dates[m])


def main():
    df = pd.read_csv(OUT / "configs.csv")
    g1 = df[(df.build_n >= 250) & (df.build_avg >= 0.05) & (df.build_td >= 3) & (df.build_yrs_pos >= 4)]
    surv = g1[(g1.check_avg >= 0.03) & (g1.check_td >= 1.5)].copy()
    surv["k"] = surv.key.map(eval)
    wanted_by_tf = {}
    for k in surv.k:
        wanted_by_tf.setdefault(k[3], set()).add((k[0], k[1], k[2]))
    jobs = [(sym, tf, w) for tf, w in wanted_by_tf.items() for sym in S.UNIVERSE]
    with Pool(8) as pool:
        lists = [r for part in pool.map(gen, jobs) for r in part]
    L = [f"{len(surv)} survivors of the first pass, {surv.k.nunique()} distinct setups; re-scored with real exit times"]
    res = []
    for key, grp in surv.groupby("key"):
        k = eval(key)
        fam, par, grid, tf, gname, side = k
        parts = [x for x in lists if x["key"] == (fam, par, grid, tf)]
        ent, ex, R, dr, ra = (np.concatenate([x[f] for x in parts]) for f in ("ent", "exit", "R", "dir", "ratio"))
        g = GATES[gname]
        m = (ra <= g) if np.isfinite(g) else np.ones(len(R), bool)
        if side != "both":
            m &= (dr > 0) if side == "long" else (dr < 0)
        o = np.argsort(ent[m], kind="stable")
        ent, ex, R = ent[m][o], ex[m][o], R[m][o].astype(float)
        for _, r in grp.iterrows():
            kp = realtime(ent, ex, R, r["T"], r["L"])
            b, c, e = (full(ent[kp], R[kp], p) for p in ("build", "check", "exam"))
            res.append({"key": key, "T": r["T"], "L": r["L"], "first_build": r.build_avg, "first_check": r.check_avg,
                        "b_n": b.get("n"), "b_avg": b.get("avg", np.nan), "b_td": b.get("td", np.nan), "b_yrs": b.get("yrs_pos", 0),
                        "c_avg": c.get("avg", np.nan), "c_td": c.get("td", np.nan), "e": e})
        base = realtime(ent, ex, R, np.inf, np.inf)
        bb = full(ent[base], R[base], "build")
        cc = full(ent[base], R[base], "check")
        L.append(f"{key}: no daily stop build {bb.get('avg', np.nan):+.3f} (t {bb.get('td', np.nan):+.1f}) check {cc.get('avg', np.nan):+.3f}")
    R_ = pd.DataFrame(res)
    R_["g1"] = (R_.b_n >= 250) & (R_.b_avg >= 0.05) & (R_.b_td >= 3) & (R_.b_yrs >= 4)
    R_["g2"] = R_.g1 & (R_.c_avg >= 0.03) & (R_.c_td >= 1.5)
    L.append(f"with real timing: G1 {int(R_.g1.sum())} | G1+G2 {int(R_.g2.sum())} of {len(R_)}")
    cols = ["key", "T", "L", "first_build", "first_check", "b_n", "b_avg", "b_td", "b_yrs", "c_avg", "c_td"]
    L.append(R_.sort_values("c_td", ascending=False)[cols].head(25).round(3).to_string())
    fin = R_[R_.g2].sort_values("c_td", ascending=False).head(10)
    L.append("EXAM 2025-26 (once, best 10 G1+G2 by check t):" if len(fin) else "no G1+G2 with real timing: no exam")
    for _, r in fin.iterrows():
        e = r.e
        ok = e.get("n", 0) >= 20 and e["avg"] > 0.03 and e["td"] >= 2 and e["mo_pos"] >= 0.5
        L.append(f"   {r.key} T {r['T']} L {r['L']}: exam n {e.get('n')} avg {e.get('avg', np.nan):+.3f} t {e.get('td', np.nan):+.1f} "
                 f"months up {100 * e.get('mo_pos', 0):.0f}% -> {'PASS' if ok else 'FAIL'}")
    txt = "\n".join(L)
    print(txt)
    (OUT / "fixed.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
