"""Round 133: which way out wins 50% of the trades and still makes money? Plan: results/ROUND133_PLAN.md"""
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round125 as B  # noqa: E402
import round132 as T  # noqa: E402
X, F, U, H = T.X, B.F, T.X.U, B.H
OUT = B.ROOT / "results/round133"
EX = [("BASE", None, None)] + [(f"{t}R", t, None) for t in (.5, .75, 1, 1.5, 2, 3)] + [(f"HALF {t}R", None, t) for t in (.5, .75, 1, 1.5, 2)] + [("BE1", None, "BE")]
SETUPS = [("Y", "GOLD", "1h"), ("Y", "GOLD", "30m"), ("Y", "GOLD", "15m"), ("Y", "BTCUSD", "1h"), ("Y", "ETHUSD", "1h"), ("B", "GOLD", "1h"), ("B", "BTCUSD", "4h"), ("B", "ETHUSD", "4h")]
PER = T.PER


def leg(m, j, a, px, d, stop, end, tp):
    """One position filled at px in minute j, watched from minute a on. -> (exit price, exit minute, "stop" / "target" / "end"). Same order of events as round115.sim."""
    a0, w = a, 1440
    while a < end:
        b = min(end, a + w)
        s_, sp = slice(a, b), m.sp[a:b]
        hit = (m.l[s_] <= stop) if d > 0 else (m.h[s_] + sp >= stop)
        s = int(np.argmax(hit)) if hit.any() else None
        k = None
        if tp is not None:
            th = (m.h[s_] >= tp) if d > 0 else (m.l[s_] + sp <= tp)
            if a == j:
                th[0] = False
            if th.any():
                k = int(np.argmax(th))
        if k is not None and (s is None or k < s):
            x = a + k
            return (max(tp, m.o[x]) if d > 0 else min(tp, m.o[x] + sp[k])), x, "target"
        if s is not None:
            x = a + s
            return (stop if x == j else (min(stop, m.o[x]) if d > 0 else max(stop, m.o[x] + sp[s]))), x, "stop"
        a, w = b, w * 2
    x = max(min(end, m.n - 1), a0)
    return m.o[x] + (m.sp[x] if d < 0 else 0.0), x, "end"


def trade(m, j, px, d, dist, end, base, ex):
    """R of the whole trade and its last minute."""
    _, one, half = ex
    end, stop = max(end, j + 1), px - d * dist
    res = lambda q, x: ((q - px) * d + m.swap(j, x, d, px)) / dist  # noqa: E731
    tb = px + d * base * dist if base else None
    if half is None:
        q, x, _ = leg(m, j, j, px, d, stop, end, px + d * one * dist if one else tb)
        return res(q, x), x
    t = 1 if half == "BE" else half
    q, x, how = leg(m, j, j, px, d, stop, end, px + d * t * dist)
    if how != "target" or (base and t >= base):
        return res(q, x), x
    q2, x2, _ = leg(m, j, x + 1, px, d, px, max(end, x + 1), tb)
    return (res(q2, x2) if half == "BE" else .5 * res(q, x) + .5 * res(q2, x2)), x2


def entries(a):
    """(minute, price, side, stop distance, last minute, normal target in R) of every signal, and the pool of random entries."""
    kind, sym, tf = a
    if kind == "Y":
        W = U.World(sym)
        m, B4, b = W.m, W.B4, W.low(tf)
        O, k4, nb = m.o[b["cut"]], b["k4"], b["nb"]
        up, out, pool = np.sign(B4["C"] - B4["E"][200]), [], []
        for d in (1, -1):
            bad = up != d
            nx, on = np.r_[X.F.next_true(bad), B4["nb"]], b["ok"] & ~bad[k4]
            y = T.signals("ONE", b, O, (20, 50), d)[0]
            for l_, idx in ((out, y[on[y]]), (pool, np.flatnonzero(on))):
                for i in idx:
                    j = int(b["end"][i])
                    if i >= nb - 1 or j >= m.n - 1:
                        continue
                    px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
                    dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
                    lim = int(np.r_[B4["end"], m.n - 1][nx[min(k4[i] + 1, B4["nb"])]])
                    l_.append((j, px, d, dist, min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(lim, j + 1)), 5 if sym == "GOLD" else None, at))
        return m, sorted(out), sorted(pool), 0
    m, gold = H.R.R28.Mkt(sym), sym == "GOLD"
    cut, end, Hi, Lo, C, tr, _ = H.bars(m, 1 if gold else 4)
    A, te = H.ew(tr, alpha=1 / (14 if gold else 24)), np.minimum(end, m.n - 1)
    act = H.manila(m.t[te]) >= 6
    if gold:
        hh, E = pd.Series(Hi).rolling(360).max().shift(1).to_numpy(), H.ew(C, span=400)
        hr = (pd.DatetimeIndex(m.t[te]) + pd.Timedelta(hours=7)).hour.to_numpy()
        ok = (C > E) & (hr >= 9) & (hr < 23) & act
        P = [[(i, i) for i in np.flatnonzero(q) if i >= 2000] for q in (ok & (C > hh), ok)]
    else:
        M = H.ew(C, span=24)
        U_, nx, out_ = M + 2 * A, F.next_true(act), F.next_true((C < M) & act)
        P = [[(i, nx[i]) for i in np.flatnonzero(q) if i >= 300 and nx[i] < len(cut) - 2 and C[nx[i]] >= M[nx[i]]] for q in ((C > U_) & np.r_[False, C[:-1] <= U_[:-1]], C > M)]
    L = []
    for pairs in P:
        L.append([])
        for i, e in pairs:
            j = int(end[e])
            if j < m.n - 1:
                L[-1].append((j, m.o[j] + m.sp[j], 1, 2 * A[i], m.n - 1 if gold else int(end[min(out_[e + 1], len(cut) - 2)]), 2.5 if gold else None, A[i]))
    return m, L[0], L[1], 180 if gold else 0


def run(m, E, ex, gap):
    rows, busy = [], -1
    for j, px, d, dist, end, base, _ in E:
        if j <= busy:
            continue
        r, x = trade(m, j, px, d, dist, end, base, ex)
        busy = x + gap
        if np.datetime64("2017-01-01") <= m.t[j] < np.datetime64("2026-12-01"):
            rows.append((m.t[j], m.t[x], d, r))
    return pd.DataFrame(rows, columns="tin tout d R".split())


def job(a):
    m, E, pool, gap = entries(a)
    out = {ex[0]: run(m, E, ex, gap) for ex in EX}
    good = [ex for ex in EX if ex[0] != "BASE" and (out[ex[0]].R > 0).mean() >= .5 and out[ex[0]].R.sum() > 0]
    luck, rng = {}, np.random.default_rng(133)
    if good:
        pool = [p for p in pool if np.datetime64("2017-01-01") <= m.t[p[0]] < np.datetime64("2026-12-01")]
        q = [p[3] / p[6] for p in E]                                        # stop sizes of the real trades, in ATR
        pick = rng.choice(len(pool), min(2500, len(pool)), False)
        size = rng.choice(q, len(pick))
        for ex in good:
            r = np.array([trade(m, *pool[i][:3], z * pool[i][6], *pool[i][4:6], ex)[0] for i, z in zip(pick, size)])
            n = len(out[ex[0]])
            means = rng.choice(r, (4000, n)).mean(1)
            luck[ex[0]] = (100 * (means >= out[ex[0]].R.mean()).mean(), 100 * (r > 0).mean(), 33 * r.mean())
    return a, out, luck


def line(d):
    o = d.sort_values("tout")
    c = np.r_[0, 33 * o.R.cumsum()]
    run_ = best = 0
    for r in o.R:
        run_ = run_ + 1 if r <= 0 else 0
        best = max(best, run_)
    g = [d[(d.tin >= a) & (d.tin < b)] for a, b, _ in PER]
    return (f"{len(d):4d} trades, wins {100 * (d.R > 0).mean():3.0f}% ({' / '.join(f'{100 * (q.R > 0).mean():.0f}' for q in g)}), $ a month {' / '.join(f'{33 * q.R.sum() / p[2]:.0f}' for q, p in zip(g, PER))} (average {33 * d.R.sum() / 119:.1f}), "
            f"$ a trade {33 * d.R.mean():.1f}, total ${33 * d.R.sum():,.0f}, losses in a row {best}, worst drop ${(np.maximum.accumulate(c) - c).max():,.0f}")


def main():
    with Pool(5) as p:
        got = {a: (o, l_) for a, o, l_ in p.map(job, SETUPS, chunksize=1)}
    pickle.dump(got, open(OUT / "trades.pkl", "wb"))
    L = []
    for a in SETUPS + ["ALL B"]:
        L.append(f"=== {'Your rule' if a[0] == 'Y' else 'Breakout'} {' '.join(a[1:]) if a != 'ALL B' else 'gold + BTC + ETH together'}")
        for ex in EX:
            n = ex[0]
            d = got[a][0][n] if a != "ALL B" else pd.concat([got[s][0][n] for s in SETUPS if s[0] == "B"])
            k = got[a][1].get(n) if a != "ALL B" else None
            L.append(f"  {n:10s} {line(d)}" + (f" | random entries as good {k[0]:.0f}% (they win {k[1]:.0f}%, ${k[2]:.1f} a trade)" if k else ""))
    L.append("=== bots of the running team (backtest lists)")
    for k in ("gold", "btc", "eth", "us100", "us500", "us500_dip"):
        d = pd.read_csv(B.ROOT / f"data/backtests/config_team_{k}.csv")
        L.append(f"  {k}: {len(d)} trades, wins {100 * (d.pnl > 0).mean():.0f}%, average win / average loss {d.pnl[d.pnl > 0].mean() / -d.pnl[d.pnl <= 0].mean():.1f}")
    print("\n".join(L))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
