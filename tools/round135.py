"""Round 135: the crossover and its pullback with every EMA pair, gold 5m / 15m / 1h. Plan: results/ROUND135_PLAN.md"""
import itertools
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round134 as R  # noqa: E402
Q, T, U = R.Q, R.T, R.U
OUT = Q.B.ROOT / "results/round135"
EMAS = [5, 8, 9, 10, 13, 20, 21, 34, 50, 89, 100, 144, 200]
SETS = [tuple(p) for p in itertools.combinations(EMAS, 2)] + [(5, 8, 13), (8, 13, 21), (9, 21, 50), (20, 50, 200)]
TG, PARTS = (2, 3, 5), {"1h": 1, "15m": 2, "5m": 6}
nm = lambda s: "/".join(map(str, s))  # noqa: E731


def signals(b, O, on, d):
    """{(set, entry): signal bars} on side d."""
    out = {}
    for s in SETS:
        z = (s[0], s[-1]) if s != (20, 50, 200) else (20, 50)
        E = [d * b["E"][n] for n in s]
        order = np.logical_and.reduce([x > y for x, y in zip(E[:-1], E[1:])])
        cross = np.r_[False, order[1:] & ~order[:-1]]
        out[s, "CROSS"] = np.flatnonzero(cross & on)
        p = T.BASE(b, O, z, d)[T.BODY]
        out[s, "PULL"] = p[on[p] & order[p]]
    return out


def sims(a):
    """Results of every distinct signal bar (part k of the chart)."""
    sym, tf, k, sx = a
    W = U.World(sym)
    m, B4, b = W.m, W.B4, W.low(tf)
    if sx != 1:
        m.sp = m.sp * sx
    O, k4, up = m.o[b["cut"]], b["k4"], np.sign(B4["C"] - B4["E"][200])
    t = m.t[np.minimum(b["end"], m.n - 1)]
    live = b["ok"] & (np.arange(b["nb"]) < b["nb"] - 1) & (b["end"] < m.n - 1) & (t >= R.PD[0]) & (t < R.PD[3])
    hr = pd.DatetimeIndex(t).hour.to_numpy()
    S, D = {}, []
    for d in (1, -1):
        bad = up != d
        nx = np.r_[T.X.F.next_true(bad), B4["nb"]]
        g = signals(b, O, live & ~bad[k4], d)
        chk = (hr >= 3) & (hr < 12) & (d * B4["E"][20][k4] > d * B4["E"][50][k4])
        i = np.unique(np.concatenate(list(g.values())))
        i = i[k::PARTS[tf]]
        for key, v in g.items():
            S.setdefault(key, []).append(v)
        j = b["end"][i]
        px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
        dist = np.maximum((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
        lim = np.r_[B4["end"], m.n - 1][nx[np.minimum(k4[i] + 1, B4["nb"])]]
        end = np.minimum(np.minimum(np.searchsorted(m.t, m.t[j] + U.CAP), m.n - 1), np.maximum(lim, j + 1))
        r = np.array([[Q.trade(m, int(j_), p_, d, q_, int(e_), 5, ("", g_, None)) for g_ in TG] for j_, p_, q_, e_ in zip(j, px, dist, end)]).reshape(-1, len(TG), 2)
        D.append(pd.DataFrame(dict(i=i, d=d, j=j, tin=t[i], chk=chk[i], **{f"r{g_}": r[:, n, 0] for n, g_ in enumerate(TG)}, **{f"x{g_}": r[:, n, 1].astype(int) for n, g_ in enumerate(TG)})))
    # a bar is on one side only (the 4h trend), so the bar number identifies the trade
    return a, pd.concat(D), {q: np.sort(np.concatenate(v)) for q, v in S.items()} if k == 0 else None


def gather(got):
    """{(sym, tf, spread): (table sorted by time, {(set, entry): row numbers})}"""
    out = {}
    for key in {(a[0], a[1], a[3]) for a, _, _ in got}:
        t = pd.concat([d for a, d, _ in got if (a[0], a[1], a[3]) == key]).sort_values("i").reset_index(drop=True)
        S = next(s for a, _, s in got if (a[0], a[1], a[3]) == key and s is not None)
        out[key] = t, {q: np.searchsorted(t.i.to_numpy(), v) for q, v in S.items()}
    return out


def book(t, rows, g, chk):
    j, x, c = t.j.to_numpy()[rows], t[f"x{g}"].to_numpy()[rows], t.chk.to_numpy()[rows]
    busy, keep = -1, []
    for n in range(len(rows)):
        if (c[n] or not chk) and j[n] > busy:
            keep.append(rows[n])
            busy = x[n]
    return t.iloc[keep]


def show(t, rows, g, chk):
    return R.line(book(t, rows, g, chk).rename(columns={f"r{g}": "R"}), "R")


def flat(D):
    """Long lists of (version, trade row) per chart, for fast sums."""
    V, F = [], {}
    for tf in PARTS:
        t, S = D["GOLD", tf, 1]
        c, rows, ver = t.chk.to_numpy(), [], []
        for (s, e), v in S.items():
            for chk in (False, True):
                w = v[c[v]] if chk else v
                rows.append(w)
                ver.append(np.full(len(w), len([q for q in V if q[0] == tf])))
                V.append((tf, s, e, chk))
        F[tf] = np.concatenate(rows), np.concatenate(ver), sum(q[0] == tf for q in V)
    return V, F


def stats(F, tab):
    """t-value over all, t-value on 2017-22, $ a trade per period and counts: arrays (version, target)."""
    A = [[], [], [], []]
    for tf, (rows, ver, n) in F.items():
        per, Z = tab[tf]
        key = ver * 3 + per[rows]
        N = np.bincount(key, minlength=3 * n).reshape(n, 3)
        s1 = np.stack([np.bincount(key, Z[rows, g], 3 * n).reshape(n, 3) for g in range(len(TG))], 1)
        s2 = np.stack([np.bincount(key, Z[rows, g] ** 2, 3 * n).reshape(n, 3) for g in range(len(TG))], 1)
        tv = lambda a, b, c: (a / np.maximum(c, 1)) / np.sqrt(np.maximum(b / np.maximum(c, 1) - (a / np.maximum(c, 1)) ** 2, 1e-9) / np.maximum(c, 1))  # noqa: E731
        A[0].append(tv(s1.sum(2), s2.sum(2), N.sum(1)[:, None]))
        A[1].append(tv(s1[:, :, 0], s2[:, :, 0], N[:, :1]))
        A[2].append(s1 / np.maximum(N, 1)[:, None])
        A[3].append(N)
    return [np.concatenate(a) for a in A]


def shuffle(a):
    F, tab, grp, seed, times = a
    rng, out = np.random.default_rng(seed), []
    for _ in range(times):
        q = {}
        for tf, (per, Z) in tab.items():
            o = np.lexsort((rng.random(len(per)), grp[tf]))
            z = np.empty_like(Z)
            z[np.argsort(grp[tf], kind="stable")] = Z[o]
            q[tf] = per, z
        tv, _, av, N = stats(F, q)
        ok = ((N.sum(1) >= 60) & (N >= 15).all(1))[:, None] & (av > 0).all(2)
        out.append((np.where(ok, tv, -9).max(), ok.sum()))
    return out


def main():
    t0, L = time.time(), []
    with Pool(5) as p:
        D = gather(p.map(sims, [("GOLD", tf, k, 1) for tf in ("5m", "15m", "1h") for k in range(PARTS[tf])], chunksize=1))
        pickle.dump(D, open(OUT / "trades.pkl", "wb"))
        print("simulated", {k[1]: len(v[0]) for k, v in D.items()}, f"{time.time() - t0:.0f} s", flush=True)
        L.append("round 134 candidate again (must be 165 trades, $29.2 a month): " + show(D["GOLD", "15m", 1][0], D["GOLD", "15m", 1][1][(20, 50), "PULL"], 5, True))
        V, F = flat(D)
        tab, grp = {}, {}
        for tf in PARTS:
            t = D["GOLD", tf, 1][0]
            per = np.searchsorted(R.PD, t.tin.to_numpy(), "right") - 1
            tab[tf], grp[tf] = (per, 33 * t[[f"r{g}" for g in TG]].to_numpy()), per * 2 + t.chk.to_numpy()
        tv, early, av, N = stats(F, tab)
        lk = np.array(sum(p.map(shuffle, [(F, tab, grp, 135 + k, 80) for k in range(5)], chunksize=1), []))
    enough = ((N.sum(1) >= 60) & (N >= 15).all(1))[:, None]
    good = enough & (av > 0).all(2)
    allv = N.sum(1)[:, None] * np.stack([(av[:, g] * N).sum(1) / np.maximum(N.sum(1), 1) for g in range(3)], 1) / np.maximum(N.sum(1), 1)[:, None]
    ix = {v: n for n, v in enumerate(V)}

    def neigh(v, g):
        tf, s, e, chk = v
        if len(s) != 2:
            return []
        a, b = (EMAS.index(q) for q in s)
        near = [(x, y) for x, y in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)) if 0 <= x < y < len(EMAS)]
        return [(nm((EMAS[x], EMAS[y])), ix[tf, (EMAS[x], EMAS[y]), e, chk]) for x, y in near]

    L.append(f"{tv.size} versions, {int(enough.sum() * 3)} with enough trades, {int(good.sum())} make money in every period (luck gives {lk[:, 1].mean():.0f}; as many in {100 * (lk[:, 1] >= good.sum()).mean():.0f}% of shuffles). Best t of a shuffled search: middle {np.median(lk[:, 0]):.2f}, 1 in 20 above {np.quantile(lk[:, 0], .95):.2f}")
    for tf in PARTS:
        for e in ("CROSS", "PULL"):
            for chk in (False, True):
                k = [n for n, v in enumerate(V) if v[0] == tf and v[2] == e and v[3] == chk]
                L.append(f"  {tf:3s} {e:5s} {'with checks' if chk else 'no checks  '}: {int(good[k].sum())} of {len(k) * 3} in every period; middle version $ a trade at 2R / 3R / 5R: {' / '.join(f'{np.median(allv[k, g]):.1f}' for g in range(3))}; share making money overall {' / '.join(f'{100 * (allv[k, g] > 0).mean():.0f}%' for g in range(3))}")

    def say(n, g):
        tf, s, e, chk = V[n]
        t, S = D["GOLD", tf, 1]
        q = neigh(V[n], g)
        near = "; neighbours " + ", ".join(f"{a} {allv[k, g]:.1f}{'*' if good[k, g] else ''}" for a, k in q) if q else ""
        return f"{tf} {nm(s)} {e} {'+checks' if chk else 'no checks'} {TG[g]}R: {show(t, S[s, e], TG[g], chk)} | t {tv[n, g]:.2f}, shuffled search as good {100 * (lk[:, 0] >= tv[n, g]).mean():.0f}%{near}"

    top = np.argsort(-np.where(good, tv, -9), axis=None)[:25]
    L.append("=== best versions over all years ($ a trade; * = that neighbour makes money in every period)")
    fin = []
    for q in top:
        n, g = np.unravel_index(q, tv.shape)
        if good[n, g]:
            L.append("  " + say(n, g))
            fin.append((V[n], TG[g]))
    L.append("=== honest picks: best on 2017-22 only")
    for q in np.argsort(-np.where(enough & (N[:, :1] >= 40), early, -9), axis=None)[:8]:
        L.append("  " + say(*np.unravel_index(q, tv.shape)))
    L.append("=== the best 3 of each chart and entry")
    for tf in PARTS:
        for e in ("CROSS", "PULL"):
            k = np.array([v[0] == tf and v[2] == e for v in V])[:, None]
            for q in np.argsort(-np.where(good & k, tv, -9), axis=None)[:3]:
                n, g = np.unravel_index(q, tv.shape)
                if good[n, g] and k[n, 0]:
                    L.append("  " + say(n, g))
    L.append("=== the user's known lines, 5R, with checks")
    for s in ((8, 21), (9, 21), (13, 21), (20, 50), (50, 200), (5, 8, 13), (8, 13, 21), (9, 21, 50), (20, 50, 200)):
        for tf in PARTS:
            for e in ("CROSS", "PULL"):
                t, S = D["GOLD", tf, 1]
                L.append(f"  {tf} {nm(s)} {e}: {show(t, S[s, e], 5, True)}")
    pickle.dump((V, tv, early, av, N, lk, fin), open(OUT / "search.pkl", "wb"))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L), f"\n{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
