"""Round 140: more and better trades from the user's 20/50 pullback. Plan: results/ROUND140_PLAN.md
    python tools/round140.py SYM [SYM ...]   -> results/round140/<SYM>.pkl (all trades of every version, not for git)"""
import itertools
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round134 as R  # noqa: E402
Q, T, U = R.Q, R.T, R.U
OUT = Q.B.ROOT / "results/round140"
TF = {"10m": 10, "15m": 15, "20m": 20, "30m": 30, "1h": 60}
U.TFS.update(TF)
VER = list(itertools.product(("FRESH", "AGAIN"), ("BODY", "WICK"), (1, 3)))
EXITS = {"5R": (5, ("", None, None)), "3R": (3, ("", None, None)), "HALF2": (5, ("", None, 2)), "RIDE50": (None, ("", None, None))}
MAJ = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "NZDUSD", "USDCAD", "USDCHF"]
SYMS = ["GOLD", *MAJ, "BTCUSD", "ETHUSD", "US100Cash", "US500Cash", "US30Cash", "US2000Cash", "GER40Cash", "UK100Cash", "JP225Cash"]


def signals(b, O, on, d):
    """{version: True at signal bars} on side d. All in d x price, so sells are buys of the mirror."""
    f, w, o, c = d * b["E"][20], d * b["E"][50], d * O, d * b["C"]
    h, lo = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"])
    n = np.arange(b["nb"])
    last = lambda v: np.maximum.accumulate(np.where(v, n, -1))  # noqa: E731
    back = lambda v, k: np.r_[np.full(k, v[0]), v[:-k]]  # noqa: E731
    bot, up = np.minimum(o, c), f > w
    x, away = last(T.S.X.crosses(up) & b["ok"]), last(up & (bot > f))
    off, past = last(~up), last(bot < w)
    out = {}
    for start, touch, wait in VER:
        if start == "FRESH":
            live, since = (x >= 0) & (np.maximum(off, past) <= x) & (n - 1 > x), x
        else:
            since = np.maximum(off, past)
            live = up & (bot >= w) & (since < n)
        hit = (bot if touch == "BODY" else lo) <= f
        sig = np.zeros(len(n), bool)
        for k in range(1, wait + 1):
            hp = back(h, k)
            ok = back(hit & (c < o), k) & (back(away, k + 1) >= since) & (n - k > since) & (c > hp) & (c > o)
            if start == "AGAIN":
                ok &= back(away, k + 1) > since
            for q in range(1, k):
                ok &= back(c, q) <= hp                                   # the first close beyond the pullback candle
            sig |= ok
        out[start, touch, wait] = sig & live & on
    return out


def job(a):
    sym, tfs, sx = a
    W = U.World(sym)
    m, B4 = W.m, W.B4
    m.sp = m.sp * sx
    up, res = np.sign(B4["C"] - B4["E"][200]), {}
    rng = np.random.default_rng(140)
    for tf in tfs:
        b = W.low(tf)
        O, k4, nb = m.o[b["cut"]], b["k4"], b["nb"]
        t = m.t[np.minimum(b["end"], m.n - 1)]
        live = b["ok"] & (np.arange(nb) < nb - 1) & (b["end"] < m.n - 1) & (t >= R.PD[0]) & (t < R.PD[3])
        hr = pd.DatetimeIndex(t).hour.to_numpy()
        D, rnd = [], []
        for d in (1, -1):
            bad = up != d
            nx = np.r_[T.X.F.next_true(bad), B4["nb"]]
            on = live & ~bad[k4] & (d * B4["E"][20][k4] > d * B4["E"][50][k4])
            S = signals(b, O, on, d)
            out50 = np.r_[T.X.F.next_true(d * b["C"] < d * b["E"][50]), nb]
            i = np.flatnonzero(np.logical_or.reduce(list(S.values())))
            pool = np.flatnonzero(on & (hr >= 3) & (hr < 12))
            pool = np.sort(rng.choice(pool, min(len(pool), 1000), replace=False))
            for idx, real in ((i, True), (pool, False)):
                j = b["end"][idx]
                px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][idx]
                dist = np.maximum((px - (b["L"][idx] - at)) if d > 0 else (b["H"][idx] + at - px), .5 * at)
                lim = np.r_[B4["end"], m.n - 1][nx[np.minimum(k4[idx] + 1, B4["nb"])]]
                end = np.minimum(np.minimum(np.searchsorted(m.t, m.t[j] + U.CAP), m.n - 1), np.maximum(lim, j + 1))
                e50 = np.minimum(end, np.maximum(np.r_[b["end"], m.n - 1][out50[np.minimum(idx + 1, nb)]], j + 1))
                r = {}
                for e, (base, ex) in (EXITS.items() if real else (("5R", EXITS["5R"]),)):
                    z = [Q.trade(m, int(j_), p_, d, q_, int(n_), base, ex) for j_, p_, q_, n_ in zip(j, px, dist, e50 if e == "RIDE50" else end)]
                    r[f"r {e}"], r[f"x {e}"] = np.array([v[0] for v in z]), np.array([v[1] for v in z], int)
                g = pd.DataFrame(dict(i=idx, d=d, j=j, tin=t[idx], hr=hr[idx], px=px, dist=dist, atr=at, **r))
                if real:
                    for v, s in S.items():
                        g[" ".join(map(str, v))] = s[idx]
                (D if real else rnd).append(g)
        res[tf] = pd.concat(D).sort_values("j").reset_index(drop=True), pd.concat(rnd)
        tx = m.t
        for e in EXITS:
            res[tf][0][f"t {e}"] = tx[np.minimum(res[tf][0][f"x {e}"], m.n - 1)]
    return sym, res


def book(t, keep, e):
    """One trade at a time."""
    q = t[keep]
    busy, k = -1, []
    for n, (j, x) in enumerate(zip(q.j.to_numpy(), q[f"x {e}"].to_numpy())):
        if j > busy:
            k.append(n)
            busy = x
    return q.iloc[k]


def show(b, e):
    return R.line(b.rename(columns={f"r {e}": "R"}), "R")


BASE = "FRESH BODY 1"
WIN = {"3-10": (3, 10), "3-12": (3, 12), "all day": (0, 24)}


def hours(t, w):
    return (t.hr >= WIN[w][0]) & (t.hr < WIN[w][1])


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    sx = 1.0
    if sys.argv[1] == "x1.5":
        sx = float(sys.argv.pop(1)[1:])
    todo = [(s, list(TF), sx) for s in (SYMS if sys.argv[1] == "all" else sys.argv[1:])]
    with Pool(4, maxtasksperchild=1) as p:
        for s, r in p.imap_unordered(job, todo, chunksize=1):
            pickle.dump(r, open(OUT / f"{s}{'' if sx == 1 else ' x1.5'}.pkl", "wb"))
            t = r["15m"][0]
            print(s, {w: show(book(t, t[BASE] & hours(t, w), "5R"), "5R")[:150] for w in ("3-10", "3-12")}, flush=True)
