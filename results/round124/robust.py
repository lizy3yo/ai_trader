"""Tougher checks of the 2 ATR stop on the crypto Keltner setup, rebuilt on the code of results/round120/human.py."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
RT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RT / "tools"), str(RT / "results/round120")]
import human as H, round115 as F, round120 as Q
R, S, P3 = H.R, ("BTCUSD", "ETHUSD"), (1.5, 1.75, 2.0, 2.25, 2.5, 3.0, 3.5)


def crypto(m, awake=1, sl=3.0, mult=1.0, late=0, n=24):
    cut, end, Hi, L, C, tr, b = H.bars(m, 4); A = H.ew(tr, alpha=1 / n); M = H.ew(C, span=n); up = M + 2 * A
    act = H.manila(m.t[np.minimum(end, m.n - 1)]) >= 6 if awake else np.ones(len(cut), bool)
    rows, i = [], 300
    while i < len(cut) - 4:
        if C[i] > up[i] and C[i - 1] <= up[i - 1]:
            e = i
            while e < len(cut) - 3 and not act[e]: e += 1
            e += late
            if C[e] < M[e]: i = e + 1; continue
            j = int(end[e]); px = m.o[j] + m.sp[j] * mult; x = e + 1
            while x < len(cut) - 2 and not (C[x] < M[x] and act[x]): x += 1
            r, z = F.sim(m, j, px, 1, px - sl * A[i], int(end[x]), 999.0, mult, False)
            rows.append((m.t[j], m.t[z], r)); i = max(int(np.searchsorted(end, z, "right")), e + 1)
        else: i += 1
    return rows


def everybar(m, sl):
    cut, end, Hi, L, C, tr, b = H.bars(m, 4); A = H.ew(tr, alpha=1 / 24); M = H.ew(C, span=24); act = H.manila(m.t[np.minimum(end, m.n - 1)]) >= 6
    nx = F.next_true((C < M) & act); rows = []
    for e in np.flatnonzero((C > M) & act):
        if e < 300 or e > len(cut) - 4: continue
        j = int(end[e]); px = m.o[j] + m.sp[j]
        r, z = F.sim(m, j, px, 1, px - sl * A[e], int(end[min(nx[e + 1], len(cut) - 2)]), 999.0, 1.0, False); rows.append((m.t[j], m.t[z], r))
    return rows


def job(a):
    s, kind, kw = a; m = R.R28.Mkt(s); kw = dict(kw)
    q = everybar(m, **kw) if kind == "every" else H.gold(m, 1) if kind == "gold" else crypto(m, **kw)
    g = pd.DataFrame(q, columns=["tin", "tout", "R"]).query("tin >= '2017-01-01'"); g["sym"] = s
    g["per"] = np.searchsorted(np.array([np.datetime64(x) for x, _ in R.PER.values()]), g.tin.to_numpy(), "right") - 1
    return a, g


K = lambda s, **k: (s, "kelt", tuple(sorted(k.items())))  # noqa: E731
MO = np.array([72, 24, 23])
pm = lambda g, c=0: np.array([(v := g.R[g.per == p]).sum() - v.nlargest(c).sum() for p in range(3)]) * 33 / MO  # noqa: E731
f = lambda v: " / ".join(f"{x:+.0f}" for x in v)  # noqa: E731


def dd(g, p=None):
    g = g.sort_values("tout"); g = g if p is None else g[g.per == p]; c = (g.R * 33).cumsum().to_numpy()
    return (np.maximum.accumulate(np.r_[0, c])[1:] - c).max()


if __name__ == "__main__":
    jobs = [K(s, sl=x) for s in S for x in P3] + [K(s, sl=x, mult=2.0) for s in S for x in (2.0,)] + [K(s, sl=2.0, late=1) for s in S] + [K(s, sl=x, awake=0) for s in S for x in (2.0, 3.0)] + [(s, "every", (("sl", 2.0),)) for s in S] + [("GOLD", "gold", ())]
    with Pool(4) as p: D = dict(p.map(job, jobs, chunksize=2))
    T = pd.read_pickle(RT / "results/round124/trades.pkl")
    tk = lambda si, u, x, s=S: T[T.sym.isin(s) & (T.s == si) & (T.f == 0) & (T.u == u) & (T.x == x)]  # noqa: E731
    both = lambda **k: pd.concat([D[K(s, **k)] for s in S])  # noqa: E731
    out, two, three = [], both(sl=2.0), both(sl=3.0)
    a = tk(9, 1, 5); out.append(f"rebuilt: {len(two)} trades here, {len(a)} in the main run, same entries {int(two.tin.isin(a.tin).sum())}, total {two.R.sum():.2f} R vs {a.R.sum():.2f} R")
    for x in P3: g = both(sl=x); out.append(f"A stop {x:4} ATR: $ a month {f(pm(g))} | average ${pm(g) @ MO / 119:.0f}, worst drop ${dd(g):,.0f}, per $100 of drop ${100 * (pm(g) @ MO / 119) / dd(g):.1f} | each period {' / '.join(f'{100 * pm(g)[p] / dd(g, p):.1f}' for p in range(3))} | {Q.hand(g)[1].split(', worst drop')[0]}")
    for s in S: out.append(f"B {s}: 2 ATR {f(pm(D[K(s, sl=2.0)]))} | 3 ATR {f(pm(D[K(s, sl=3.0)]))}")
    out.append(f"C 2x spread {f(pm(both(sl=2.0, mult=2.0)))} | one candle late {f(pm(both(sl=2.0, late=1)))}")
    out.append("D without the best 2 / 5 of each period: 2 ATR " + f(pm(two, 2)) + " | " + f(pm(two, 5)) + " ;  3 ATR " + f(pm(three, 2)) + " | " + f(pm(three, 5)))
    rng, bt = np.random.default_rng(3), []
    for p in range(3):
        t = sum(rng.choice((e := D[(s, "every", (("sl", 2.0),))]).R[e.per == p].to_numpy(), (5000, int((D[K(s, sl=2.0)].per == p).sum()))).sum(1) for s in S)
        bt.append(100 * (t < two.R[two.per == p].sum()).mean())
    out.append("E beats random " + " / ".join(f"{v:.1f}%" for v in bt))
    out.append(f"always awake (bots): 2 ATR {f(pm(both(sl=2.0, awake=0)))} drop ${dd(both(sl=2.0, awake=0)):,.0f} | 3 ATR {f(pm(both(sl=3.0, awake=0)))} drop ${dd(both(sl=3.0, awake=0)):,.0f}")
    for n, q in (("all 3 ATR", pd.concat([D[("GOLD", "gold", ())], three])), ("crypto 2 ATR, gold 3 ATR", pd.concat([D[("GOLD", "gold", ())], two])), ("all 2 ATR", pd.concat([tk(2, 1, 5, ("GOLD",)), two]))):
        out.append(f"together, {n}: {Q.hand(q)[1]} | average ${pm(q) @ MO / 119:.0f}, per $100 of drop ${100 * (pm(q) @ MO / 119) / dd(q):.1f}, each period {' / '.join(f'{100 * pm(q)[p] / dd(q, p):.1f}' for p in range(3))}")
    for n, si, u in (("5m trigger 3 ATR", 10, 0), ("15m trigger 3 ATR", 11, 0), ("1h trigger 3 ATR", 12, 0), ("5m trigger, lowest wick of 20", 10, 4), ("15m trigger, lowest wick of 20", 11, 4), ("1h trigger, lowest wick of 20", 12, 4)):
        g = tk(si, u, 5); out.append(f"crypto {n}: {f(pm(g))} | average ${pm(g) @ MO / 119:.0f}, worst drop ${dd(g):,.0f}, per $100 of drop ${100 * (pm(g) @ MO / 119) / dd(g):.1f}, each period {' / '.join(f'{100 * pm(g)[p] / dd(g, p):.1f}' for p in range(3))} | without best 2 {f(pm(g, 2))} | {' ; '.join(s + ' ' + f(pm(g[g.sym == s])) for s in S)}")
    print("\n".join(out)); Path(__file__).with_name("robust.txt").write_text("\n".join(out), encoding="utf-8")
