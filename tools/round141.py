"""Round 141: every EMA crossover from 1 to 50 on 1m to 5m. Plan: results/ROUND141_PLAN.md
    python tools/round141.py SYM 1 2 3 4 5   -> results/round141/<SYM>_<n>m.pkl (not for git)"""
import itertools
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round28 as R28  # noqa: E402
OUT = Path(__file__).resolve().parents[1] / "results/round141"
TG, CAP = (1, 2, 3, 5), 5 * 1440
PD = np.array(["2017-01-01", "2023-01-01", "2025-01-01", "2026-12-01"], "datetime64[ns]")
PAIRS = list(itertools.combinations(range(1, 51), 2))
PULL = list(itertools.combinations((3, 5, 8, 10, 13, 15, 20, 21, 25, 30, 34, 40, 50), 2))
GRP = ("ALL", "TREND", "CHECKS")
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()  # noqa: E731


def bars(m, mins):
    """17:00 New York grid (as round 119). cut = first minute, end = first minute after the bar."""
    key = (m.t + np.timedelta64(7, "h")).astype("datetime64[m]").astype("int64") // mins
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    end = np.r_[cut[1:], m.n]
    if mins == 240:
        k = end - cut >= 120
        cut, end = cut[k], end[k]
    H, L, C = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[end - 1]
    if mins == 240:                                            # reduceat runs into skipped stubs: redo those bars exactly
        H, L = (np.array([f(a[p:q]) for p, q in zip(cut, end)]) for f, a in ((np.max, m.h), (np.min, m.l)))
    pc = np.r_[np.nan, C[:-1]]
    return cut, end, H, L, C, pd.Series(np.fmax(H, pc) - np.fmin(L, pc)).rolling(14).mean().to_numpy()


def outcomes(m, j, d, px, dist):
    """R and last minute per target for entries in minute j (rows: targets). Same order of events as round133.leg."""
    N, G = len(j), len(TG)
    r, x = np.full((G, N), np.nan, np.float32), np.zeros((G, N), np.int32)
    stop, act, k = px - d * dist, np.arange(N), 0
    tp = [px + d * g * dist for g in TG]
    last = np.minimum(j + CAP, m.n - 1)
    while len(act):
        q = j[act] + k
        sp, op = (m.sp[q], m.o[q]) if d < 0 else (0.0, m.o[q])
        done = q >= last[act]
        if done.any():
            a, y = act[done], q[done]
            v = (m.o[y] + (m.sp[y] if d < 0 else 0) - px[a]) * d / dist[a]
            for g in range(G):
                u = np.isnan(r[g, a])
                r[g, a[u]], x[g, a[u]] = v[u], y[u]
            act, q, op = act[~done], q[~done], op[~done]
            sp = sp[~done] if d < 0 else 0.0
        S = stop[act]
        hit = (m.l[q] <= S) if d > 0 else (m.h[q] + sp >= S)
        if hit.any():
            a, y = act[hit], q[hit]
            f = S[hit] if k == 0 else (np.minimum(S[hit], op[hit]) if d > 0 else np.maximum(S[hit], op[hit] + sp[hit]))
            v = (f - px[a]) * d / dist[a]
            for g in range(G):
                u = np.isnan(r[g, a])
                r[g, a[u]], x[g, a[u]] = v[u], y[u]
        if k:
            fav = m.h[q] if d > 0 else m.l[q] + sp
            for g in range(G):
                w = ~hit & ((fav >= tp[g][act]) if d > 0 else (fav <= tp[g][act]))
                if w.any():
                    a = act[w]
                    u = np.isnan(r[g, a])
                    z = op[w] + (sp[w] if d < 0 else 0)
                    f = np.maximum(tp[g][a], z) if d > 0 else np.minimum(tp[g][a], z)
                    r[g, a[u]], x[g, a[u]] = ((f - px[a]) * d / dist[a])[u], q[w][u]
        act = act[~hit & np.isnan(r[G - 1, act])]
        k += 1
    for g in range(G):
        nights = m.cum[m.rk[x[g]]] - m.cum[m.rk[j]]
        r[g] += (nights * (m.lng if d > 0 else m.sht) * px / m.ref / dist).astype(np.float32)
    return r, x


def stat(rows, per, mask, r):
    """n, sum, sum of squares, wins per period (3 x 4)."""
    s = rows[mask[rows]]
    p, v = per[s], r[s].astype(float)
    return np.stack([np.bincount(p, minlength=3), np.bincount(p, v, 3), np.bincount(p, v * v, 3), np.bincount(p, v > 0, 3)], 1)


def setup(sym, mins):
    m = R28.Mkt(sym)
    c4, e4, _, _, C4, _ = bars(m, 240)
    E = {n: ema(C4, n) for n in (20, 50, 200)}
    cut, end, H, L, C, at = bars(m, mins)
    k4 = np.searchsorted(e4, end, "right") - 1
    j = np.minimum(end, m.n - 1)
    t = m.t[j]
    ok = (np.arange(len(C)) >= 260) & (k4 >= 260) & (at > 0) & (end < m.n - 1) & (t >= PD[0]) & (t < PD[3])
    hr = pd.DatetimeIndex(t).hour.to_numpy()
    grp = {}
    for d in (1, -1):
        tr = ok & (d * (C4 - E[200])[k4] > 0)
        grp[d] = ok, tr, tr & (d * (E[20] - E[50])[k4] > 0) & (hr >= 3) & (hr < 12)
    per = np.clip(np.searchsorted(PD, t, "right") - 1, 0, 2)
    side = {}
    for d in (1, -1):
        px = m.o[j] + (m.sp[j] if d > 0 else 0)
        dist = np.maximum((px - (L - at)) if d > 0 else (H + at - px), .5 * at)
        side[d] = px, np.where(ok, dist, 1.0)
    return m, dict(O=m.o[cut], H=H, L=L, C=C, j=j, ok=ok, grp=grp, per=per, side=side, nb=len(C), t=t)


def pull(b, F, S, d):
    f, w, o, c, h = d * F, d * S, d * b["O"], d * b["C"], (b["H"] if d > 0 else -b["L"])
    n = np.arange(b["nb"])
    p, last = lambda v: np.r_[v[0], v[:-1]], lambda v: np.maximum.accumulate(np.where(v, n, -1))  # noqa: E731
    bot, up = np.minimum(o, c), f > w
    x, dead, away = last(np.r_[False, up[1:] & ~up[:-1]] & b["ok"]), last(~up | (bot < w)), last(bot > f)
    return np.flatnonzero((x >= 0) & (dead <= x) & (n - 1 > x) & (p(p(away)) >= x) & (p(bot) <= p(f)) & (p(c) < p(o)) & (c > o) & (c > p(h)) & b["ok"])


def job(a):
    sym, mins = a
    t0 = time.time()
    m, b = setup(sym, mins)
    j, per, nb = b["j"], b["per"], b["nb"]
    r, x = {}, {}
    for d in (1, -1):
        px, dist = b["side"][d]
        r[d], x[d] = np.full((4, nb), np.nan, np.float32), np.zeros((4, nb), np.int32)
        for i in np.array_split(np.flatnonzero(b["ok"]), max(1, nb // 400000)):
            r[d][:, i], x[d][:, i] = outcomes(m, j[i], d, px[i], dist[i])
    cost = {d: (m.sp[j] / b["side"][d][1]).astype(np.float32) for d in (1, -1)}
    res = {}
    base = {(g, k): sum(stat(np.flatnonzero(b["ok"]), per, b["grp"][d][g], r[d][k]) for d in (1, -1)) for g in range(3) for k in range(4)}
    E = {n: ema(b["C"], n).astype(np.float32) for n in range(1, 51)}
    o_, sp_ = m.o[j], m.sp[j]
    for kind, pairs in (("CROSS", PAIRS), ("PULL", PULL)):
        for q in pairs:
            if kind == "CROSS":
                up = E[q[0]] > E[q[1]]
                sw = np.flatnonzero(up[1:] != up[:-1]) + 1
                rows = {1: sw[up[sw]], -1: sw[~up[sw]]}
                nx = np.r_[sw[1:], nb - 1]
                fl = np.zeros(len(sw), np.float32)
                s = np.where(up[sw], 1, -1)
                pay = np.where(s > 0, sp_[sw], sp_[nx])
                gross = (o_[nx] - o_[sw]) * s
                dd = np.where(s > 0, b["side"][1][1][sw], b["side"][-1][1][sw])
                fl, fg = (gross - pay) / dd, gross / dd
            else:
                rows = {d: pull(b, E[q[0]], E[q[1]], d) for d in (1, -1)}
            for g in range(3):
                for k in range(4):
                    res[kind, q, g, TG[k]] = sum(stat(rows[d], per, b["grp"][d][g], r[d][k]) for d in (1, -1))
                gc = sum(cost[d][rows[d][b["grp"][d][g][rows[d]]]].sum() for d in (1, -1))
                res[kind, q, g, "cost"] = float(gc)
                if kind == "CROSS":
                    on = np.where(s > 0, b["grp"][1][g][sw], b["grp"][-1][g][sw])
                    p, v = per[sw[on]], fl[on].astype(float)
                    res[kind, q, g, "FLIP"] = np.stack([np.bincount(p, minlength=3), np.bincount(p, v, 3), np.bincount(p, v * v, 3), np.bincount(p, v > 0, 3)], 1)
                    res[kind, q, g, "FLIPgross"] = float(fg[on].sum())
    pickle.dump((res, base), open(OUT / f"{sym}_{mins}m.pkl", "wb"))
    return f"{sym} {mins}m: {nb:,} candles, {time.time() - t0:.0f}s"


def check():
    """The fast engine against round133.trade, 300 random entries (GOLD 5m)."""
    import round133 as Q
    m, b = setup("GOLD", 5)
    i = np.sort(np.random.default_rng(1).choice(np.flatnonzero(b["ok"]), 150, replace=False))
    bad = 0
    for d in (1, -1):
        px, dist = b["side"][d]
        r, _ = outcomes(m, b["j"][i], d, px[i], dist[i])
        for k, g in enumerate(TG):
            z = [Q.trade(m, int(b["j"][q]), px[q], d, dist[q], min(int(b["j"][q]) + CAP, m.n - 1), g, ("", None, None))[0] for q in i]
            bad += (np.abs(np.array(z) - r[k]) > 1e-3).sum()
    print("engine check: 300 entries x 4 targets, different:", bad)


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check()
    else:
        with Pool(2, maxtasksperchild=1) as p:
            for s in p.imap_unordered(job, [(sys.argv[1], int(v)) for v in sys.argv[2:]]):
                print(s, flush=True)
