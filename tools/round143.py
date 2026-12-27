"""Round 143: the user's "whole body past the line" rule on the 20/50 pullback. Plan: results/ROUND143_PLAN.md
    python tools/round143.py  -> results/round143/results.txt, trades.pkl"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["x", "m1"]
import round142 as V  # noqa: E402  (gold minutes from 2015)
Z = V.Z
Q, U, F = Z.Q, Z.U, Z.T.X.F
OUT = Path(__file__).resolve().parents[1] / "results/round143"
PER = ("2015-01-01", "2017-01-01", "2023-01-01", "2025-01-01", "2027-01-01")
MON = (22, 72, 24, 23)
last = lambda v: np.maximum.accumulate(np.where(v, np.arange(len(v)), -1))  # noqa: E731
bk = lambda v, k=1: np.r_[np.full(k, v[0]), v[:-k]]  # noqa: E731


def signals(b, O, d, live):
    f, w, o, c, h = d * b["E"][20], d * b["E"][50], d * O, d * b["C"], (b["H"] if d > 0 else -b["L"])
    n, bot, top = np.arange(b["nb"]), np.minimum(o, c), np.maximum(o, c)
    up = f > w
    x, off = last(Z.T.S.X.crosses(up) & b["ok"]), last(~up)
    away, part, whole, past20 = last(up & (bot > f)), last(bot < w), last(top < w), last(top < f)
    base = live & (x >= 0) & (off <= x) & (n - 1 > x) & (bk(away, 2) >= x) & bk(c < o) & (c > o) & (c > bk(h))
    old50, new50 = part <= x, whole <= x
    on20, on50 = bk((bot <= f) & (top >= f)), bk((bot <= w) & (top >= w))
    held = bk(past20) <= bk(away, 2)                                      # no whole body past the 20 since price was last wholly on the right side
    return {"OLD": base & old50 & bk(bot <= f), "A": base & new50 & on20 & held, "B": base & new50 & on20, "C": base & new50 & (on20 | on50),
            "A20": base & old50 & on20 & held, "N50": base & new50 & bk(bot <= f)}


def run(W, tf):
    m, B4, b = W.m, W.B4, W.low(tf)
    O, k4 = m.o[b["cut"]], b["k4"]
    t = m.t[np.minimum(b["end"], m.n - 1)]
    hr = pd.DatetimeIndex(t).hour.to_numpy()
    ok = b["ok"] & (np.arange(b["nb"]) < b["nb"] - 1) & (b["end"] < m.n - 1) & (hr >= 3) & (hr < 10)
    side, rows = np.sign(B4["C"] - B4["E"][200]), []
    for d in (1, -1):
        nx = np.r_[F.next_true(side != d), B4["nb"]]
        S = signals(b, O, d, ok & (side == d)[k4] & (d * (B4["E"][20] - B4["E"][50])[k4] > 0))
        for i in np.flatnonzero(np.logical_or.reduce(list(S.values()))):
            j = int(b["end"][i])
            px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
            dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
            end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(int(np.r_[B4["end"], m.n - 1][nx[min(k4[i] + 1, B4["nb"])]]), j + 1))
            r, x = Q.trade(m, j, px, d, dist, end, 5, ("", None, None))
            rows.append(dict(i=int(i), d=d, j=j, x=int(x), t=t[i], r=33 * r, **{k: bool(v[i]) for k, v in S.items()}))
    return pd.DataFrame(rows).sort_values("j").reset_index(drop=True)


def book(T, k):
    q, busy, keep = T[T[k]], -1, []
    for n, (j, x) in enumerate(zip(q.j, q.x)):
        if j > busy:
            keep.append(n)
            busy = x
    return q.iloc[keep]


def line(name, q):
    r = q.r.to_numpy()
    p = np.searchsorted(np.array(PER[1:-1], "datetime64[ns]"), q.t.to_numpy(), "right")
    o = np.r_[0, r.cumsum()]
    dd = (np.maximum.accumulate(o) - o).max()
    y = q.groupby(pd.DatetimeIndex(q.t).year).r.sum().reindex(range(2015, 2027), fill_value=0)
    run_ = best = 0
    for v in r:
        run_ = run_ + 1 if v < 0 else 0
        best = max(best, run_)
    return (f"{name:5s} {len(q):4d} trades, wins {100 * (r > 0).mean():3.0f}%, ${r.sum():6,.0f}, a month {r.sum() / 141:5.1f} ({' / '.join(f'{r[p == k].sum() / MON[k]:4.0f}' for k in range(4))}), "
            f"drop {dd:5,.0f}, per $100 of drop {100 * r.sum() / 141 / dd:4.1f}, losses in a row {best}, years up {(y > 0).sum()}/12 | {' '.join(f'{v:.0f}' for v in y)}")


if __name__ == "__main__":
    W = U.World("GOLD")
    D = {tf: run(W, tf) for tf in ("15m", "10m", "20m", "30m")}
    pickle.dump(D, open(OUT / "trades.pkl", "wb"))
    L = []
    for tf, T in D.items():
        L += [f"=== {tf}"] + [line(k, book(T, k)) for k in ("OLD", "A", "B", "C", "A20", "N50")]
    T = D["15m"]
    for n, k in (("OLD signals that A throws out", T.OLD & ~T.A), ("OLD signals that A keeps", T.OLD & T.A), ("new signals of A", T.A & ~T.OLD)):
        L.append(f"{n}: {k.sum()}, wins {100 * (T.r[k] > 0).mean():.0f}%, ${T.r[k].mean():.1f} a trade")
    print("\n".join(L))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
