"""Round 134: confluences on the 20/50 and 8/13/21 pullback, gold 5m and 15m. Plan: results/ROUND134_PLAN.md"""
import itertools
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round133 as Q  # noqa: E402
T, U, H = Q.T, Q.U, Q.H
OUT = Q.B.ROOT / "results/round134"
EX = [("5R", 5, None), ("3R", 3, None), ("2R", 2, None), ("HALF 1R", None, 1)]
SYS = {"A": (20, 50), "C": (8, 21)}
NAME = {"A": "20/50", "C": "8/13/21"}
PD = [np.datetime64(a) for a in ("2017-01-01", "2023-01-01", "2025-01-01", "2026-12-01")]
MON = (72, 24, 23)
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()  # noqa: E731


def feats(W, b, i, d, s, px, dist):
    """Name -> yes / no for signal bars i on side d. Uses closed candles only."""
    m, E, n = W.m, b["E"], np.arange(b["nb"])
    Hi, Lo, C, at = b["H"], b["L"], b["C"], b["atr"]
    O = m.o[b["cut"]]
    h1 = W.low("1h")
    k1, k4 = np.searchsorted(h1["end"], b["end"][i], "right") - 1, b["k4"][i]
    ny = pd.DatetimeIndex(m.t[np.minimum(b["end"], m.n - 1)])[i]
    hr = ny.hour + ny.minute / 60
    up, dn = (Hi, Lo) if d > 0 else (-Lo, -Hi)                               # highs and lows seen from the trade's side
    c, o, f, w = d * C, d * O, d * E[s[0]], d * E[s[1]]
    stack = lambda q, k: (d * q["E"][8][k] > d * q["E"][13][k]) & (d * q["E"][13][k] > d * q["E"][21][k])  # noqa: E731
    F = {}
    line = f if s == (20, 50) else d * E[13]
    away = np.maximum.accumulate(np.where(np.minimum(o, c) > f, n, 0))
    cum = np.cumsum(c <= line)
    F["line held"] = (cum[i - 1] - cum[away[i - 1]] <= 1) & (c[i] > f[i])
    F["1h 20 over 50"] = d * h1["E"][20][k1] > d * h1["E"][50][k1]
    F["over 1h 200"] = d * h1["C"][k1] > d * h1["E"][200][k1]
    F["4h 20 over 50"] = d * W.B4["E"][20][k4] > d * W.B4["E"][50][k4]
    F["over own 200"] = c[i] > d * E[200][i]
    F["8/13/21 stacked"], F["1h 8/13/21 stacked"] = stack(b, i), stack(h1, k1)
    F["London"], F["New York"] = (hr >= 3) & (hr < 8), (hr >= 8) & (hr < 12)
    F["London or NY"] = F["London"] | F["New York"]
    dl = np.r_[0, np.diff(C)]
    g, ls = (pd.Series(np.maximum(q, 0)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy() for q in (dl, -dl))
    rsi = 100 * g / np.maximum(g + ls, 1e-12)
    F["RSI over 50"] = d * (rsi[i] - 50) > 0
    pu, pd_ = np.r_[0, np.diff(Hi)], np.r_[0, -np.diff(Lo)]
    pc = np.r_[C[0], C[:-1]]
    w14 = lambda q: pd.Series(q).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()  # noqa: E731
    tr = w14(np.maximum(Hi, pc) - np.minimum(Lo, pc))
    a, z = w14(np.where((pu > pd_) & (pu > 0), pu, 0)) / tr, w14(np.where((pd_ > pu) & (pd_ > 0), pd_, 0)) / tr
    F["ADX over 25"] = w14(100 * np.abs(a - z) / np.maximum(a + z, 1e-12))[i] > 25
    mac = ema(C, 12) - ema(C, 26)
    F["MACD agrees"] = d * (mac - ema(mac, 9))[i] > 0
    x = np.maximum.accumulate(np.where(np.r_[False, (f > w)[1:] & ~(f > w)[:-1]], n, 0))         # last crossover
    ent = np.r_[False, (np.minimum(o, c) <= f)[1:] & (np.minimum(o, c) > f)[:-1]]                # a body comes back to the line
    ce = np.cumsum(ent)
    F["first pullback"] = ce[i] - ce[x[i]] <= 1
    rg = np.maximum(Hi - Lo, 1e-9)
    F["strong candle"], F["big candle"] = (np.abs(C - O) / rg)[i] >= .6, (rg / at)[i] >= 1
    day = (m.t + np.timedelta64(7, "h")).astype("datetime64[D]")
    c0 = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    keep = np.r_[c0[1:], m.n] - c0 > 300                                      # skip stub days
    c0 = c0[keep]
    e0 = np.r_[c0[1:], m.n]
    DH, DL, DO, DC = np.maximum.reduceat(m.h, c0), np.minimum.reduceat(m.l, c0), m.o[c0], m.c[e0 - 1]
    td = np.searchsorted(c0, b["end"][i] - 1, "right") - 1
    y = np.maximum(td - 1, 0)
    far = d * (DH if d > 0 else DL)[y]
    F["room to yesterday's high"] = (far - d * px >= 2 * dist) | (far < d * px)
    F["above yesterday's high"] = d * px > far
    F["above today's open"], F["yesterday green"] = d * px > d * DO[td], d * (DC - DO)[y] > 0
    low2 = np.minimum(dn[i], dn[i - 1])
    F["round $50"] = np.abs(low2 - np.round(low2 / 50) * 50) <= at[i]
    F["higher highs, lows"] = d * U.structure(Hi, Lo)[i] > 0
    F["1h higher highs, lows"], F["4h higher highs, lows"] = d * U.structure(h1["H"], h1["L"])[k1] > 0, d * W.ls[k4] > 0
    F["active market"] = (at > pd.Series(at).rolling(100).mean().to_numpy())[i]
    F["lines 1 ATR apart"] = ((f - w) / at)[i] >= 1
    F["slow line rising"] = w[i] > w[np.maximum(i - 10, 0)]
    fib, sr = np.zeros(len(i), bool), np.zeros(len(i), bool)
    p = np.zeros(len(n), bool)
    v = np.lib.stride_tricks.sliding_window_view(up, 7)
    p[3:-3] = (v[:, 3] > v[:, :3].max(1)) & (v[:, 3] >= v[:, 4:].max(1))
    piv = np.flatnonzero(p)
    for q, k in enumerate(i):
        x0 = max(x[k], k - 400)
        top, bot = up[x0:k].max() if k > x0 else up[k], dn[max(x0 - 20, 0):x0 + 1].min()
        r = (top - low2[q]) / max(top - bot, 1e-9)
        fib[q] = .382 <= r <= .618
        z = piv[np.searchsorted(piv, k - 200):np.searchsorted(piv, min(x0, k - 4))]
        sr[q] = len(z) > 0 and (np.abs(up[z] - low2[q]) <= .5 * at[k]).any()
    F["Fibonacci 38-62%"], F["old high as support"] = fib, sr
    ev = pd.read_csv(Q.B.ROOT / "data/news_events.csv")
    ev = np.sort(pd.to_datetime(ev.date + " " + ev.time_et).to_numpy("datetime64[m]"))
    t = ny.to_numpy("datetime64[m]")
    q = np.searchsorted(ev, t)
    gap = np.minimum(np.abs(ev[np.minimum(q, len(ev) - 1)] - t), np.abs(ev[np.maximum(q - 1, 0)] - t))
    F["no big news"] = gap > np.timedelta64(120, "m")
    F["spread 5% or less"] = m.sp[b["end"][i]] / dist <= .05
    return {k: np.asarray(v, bool) for k, v in F.items()}


def load(a):
    """All signals of one market, chart and setup: table with the results of each way out and the confluences."""
    sym, tf, sy, sx = a
    W = U.World(sym)
    m, B4, b, s = W.m, W.B4, W.low(tf), SYS[sy]
    if sx != 1:
        m.sp = m.sp * sx
    O, k4, up, D = m.o[b["cut"]], b["k4"], np.sign(B4["C"] - B4["E"][200]), []
    for d in (1, -1):
        bad = up != d
        nx = np.r_[T.X.F.next_true(bad), B4["nb"]]
        i = T.BASE(b, O, s, d)[T.BODY]
        i = i[(b["ok"] & ~bad[k4])[i] & (i < b["nb"] - 1) & (b["end"][i] < m.n - 1)]
        if sy == "C":
            i = i[(d * b["E"][8][i] > d * b["E"][13][i]) & (d * b["E"][13][i] > d * b["E"][21][i])]
        j = b["end"][i]
        i, j = i[(m.t[j] >= PD[0]) & (m.t[j] < PD[3])], j[(m.t[j] >= PD[0]) & (m.t[j] < PD[3])]
        px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
        dist = np.maximum((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
        lim = np.r_[B4["end"], m.n - 1][nx[np.minimum(k4[i] + 1, B4["nb"])]]
        end = np.minimum(np.minimum(np.searchsorted(m.t, m.t[j] + U.CAP), m.n - 1), np.maximum(lim, j + 1))
        t = pd.DataFrame(dict(j=j, d=d, tin=m.t[j]))
        for ex in EX:
            r = [Q.trade(m, int(j_), p_, d, q_, int(e_), 5, ex) for j_, p_, q_, e_ in zip(j, px, dist, end)]
            t[ex[0]], t["x " + ex[0]] = [v[0] for v in r], [v[1] for v in r]
        F = pd.DataFrame(feats(W, b, i, d, s, px, dist))
        D.append((t, F))
    t, F = (pd.concat([q[k] for q in D], ignore_index=True) for k in (0, 1))
    o = np.argsort(t.j.to_numpy(), kind="stable")
    return t.iloc[o].reset_index(drop=True), F.iloc[o].reset_index(drop=True)


def book(t, e, keep):
    """One trade at a time."""
    busy, out = -1, []
    for j, x, k in zip(t.j, t["x " + e], keep):
        ok = k and j > busy
        out.append(ok)
        busy = x if ok else busy
    return t[np.array(out)]


def line(t, e):
    r, per = 33 * t[e].to_numpy(), np.searchsorted(PD, t.tin.to_numpy(), "right") - 1
    c = np.r_[0, np.cumsum(r)]
    run = best = 0
    for v in r:
        run = run + 1 if v <= 0 else 0
        best = max(best, run)
    sd = r.std() / max(len(r), 1) ** .5
    return (f"{len(r):4d} trades, wins {100 * (r > 0).mean():.0f}%, $ a trade {' / '.join(f'{r[per == p].mean():.1f}' if (per == p).any() else '-' for p in range(3))} (all {r.mean():.1f}, t {r.mean() / sd:.1f}), "
            f"$ a month {' / '.join(f'{r[per == p].sum() / MON[p]:.0f}' for p in range(3))} (average {r.sum() / 119:.1f}), losses in a row {best}, worst drop ${(np.maximum.accumulate(c) - c).max():,.0f}")


def search(a):
    tf, sy = a
    t, F = load(("GOLD", tf, sy, 1))
    names = list(F)
    combos = [(k,) for k in range(len(names))] + list(itertools.combinations(range(len(names)), 2))
    X = F.to_numpy()
    M = np.stack([X[:, c].all(1) for c in combos], 1).astype(np.float32)
    per = np.searchsorted(PD, t.tin.to_numpy(), "right") - 1
    N = np.stack([M[per == p].sum(0) for p in range(3)])
    one = np.array([len(c) == 1 for c in combos])

    def stat(r):
        """t-value on 2017-22 and over all, and the $ a trade per period, for every combination."""
        S = np.stack([(r[per == p] @ M[per == p]) for p in range(3)])
        S2 = np.stack([(r[per == p] ** 2 @ M[per == p]) for p in range(3)])
        tv = lambda s, q, n: (s / np.maximum(n, 1)) / np.sqrt(np.maximum(q / np.maximum(n, 1) - (s / np.maximum(n, 1)) ** 2, 1e-9) / np.maximum(n, 1))  # noqa: E731
        return tv(S[0], S2[0], N[0]), tv(S.sum(0), S2.sum(0), N.sum(0)), S / np.maximum(N, 1)
    L, rng = [f"=== {NAME[sy]} on gold {tf}: {len(t)} signals, {len(combos)} confluence sets"], np.random.default_rng(134)
    big, all3, early = N.sum(0) >= 60, (N >= 15).all(0), N[0] >= 40
    fin = []
    for e, *_ in EX:
        r = 33 * t[e].to_numpy(np.float32)
        t0, ta, avg = stat(r)
        good = big & all3 & (avg > 0).all(0)
        top = np.where(good, ta, -9)
        luck, best1, best2 = [], [], []
        for _ in range(300):
            q = r.copy()
            for p in range(3):
                k = np.flatnonzero(per == p)
                q[k] = r[rng.permutation(k)]
            _, b, v = stat(q)
            g = big & all3 & (v > 0).all(0)
            luck.append(g.sum())
            best1.append(np.where(g & one, b, -9).max())
            best2.append(np.where(g & ~one, b, -9).max())
        L.append(f"--- way out {e}. No confluence: {line(book(t, e, np.ones(len(t), bool)), e)}")
        L.append(f"    positive in every period: {int(good.sum())} of {int((big & all3).sum())} (luck gives {np.mean(luck):.0f}, more than that in {100 * np.mean(np.array(luck) >= good.sum()):.0f}% of shuffles)")
        for what, sel, bs in (("single", one, best1), ("pair", ~one, best2)):
            k = int(np.argmax(np.where(sel & early, t0, -9)))
            L.append(f"    honest pick, {what} (best on 2017-22): {' + '.join(names[c] for c in combos[k])}: {line(book(t, e, M[:, k] > 0), e)}")
            for k in np.argsort(-np.where(sel, top, -9))[:4]:
                if top[k] > 0:
                    L.append(f"    best over all, {what}: {' + '.join(names[c] for c in combos[k])}: {line(book(t, e, M[:, k] > 0), e)} | shuffled search as good {100 * np.mean(np.array(bs) >= top[k]):.0f}%")
            k = int(np.argmax(np.where(sel, top, -9)))
            fin.append((tf, sy, e, [names[c] for c in combos[k]]))
        if e in ("5R", "2R"):
            L.append("    each confluence alone, $ a trade with / without: " + "; ".join(f"{names[k]} {r[X[:, k]].mean():.1f} / {r[~X[:, k]].mean():.1f}" for k in range(len(names)) if X[:, k].any() and (~X[:, k]).any()))
    return L, fin


def check(a):
    (sym, tf, sy, sx), fs = a
    t, F = load((sym, tf, sy, sx))
    return [(f"{sym}{' at 1.5x spread' if sx != 1 else ''} {tf} {NAME[sy]} {e} {' + '.join(n)}", line(book(t, e, F[n].all(axis=1).to_numpy()), e)) for _, _, e, n in fs]


def main():
    A = [(tf, sy) for tf in ("5m", "15m") for sy in SYS]
    with Pool(4) as p:
        got = p.map(search, A, chunksize=1)
        L, fin = sum((g[0] for g in got), []), {a: g[1] for a, g in zip(A, got)}
        L.append("=== the best ones over all, at 1.5x spread and on Bitcoin and Ethereum")
        for r in p.map(check, [((s, *a, x), fin[a]) for a in A for s, x in (("GOLD", 1.5), ("BTCUSD", 1), ("ETHUSD", 1))], chunksize=1):
            L += [f"  {n}: {v}" for n, v in r]
    pickle.dump(fin, open(OUT / "finalists.pkl", "wb"))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
