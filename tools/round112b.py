"""Round 112 follow-up (after the results): how solid is the crypto 4h analyst (SCORE, buys), and can it stand in for the Keltner bot?

    python tools/round112b.py   -> results/round112/robust.txt
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round99b as K  # noqa: E402
import round105 as Z  # noqa: E402
import round112 as A  # noqa: E402

VOTES = ("close>EMA20", "EMA20>EMA50", "close>EMA200", "20-bar change", "100-bar change", "20-bar breakout", "MACD", "DI", "6x chart EMA", "5-bar change")


def votes(B):
    """The 10 votes of round112.score, one row each (+1 / 0 / -1)."""
    keep = []
    real = np.array
    H, Lo, C = B["H"], B["L"], B["C"]
    e20, e50, e200 = A.ema(C, 20), A.ema(C, 50), A.ema(C, 200)
    hh, ll = A.back(A.roll(H, 20, "max"), 1), A.back(A.roll(Lo, 20, "min"), 1)
    brk = pd.Series(np.where(C > hh, 1.0, np.where(C < ll, -1.0, np.nan))).ffill().fillna(0).to_numpy()
    macd = A.ema(C, 12) - A.ema(C, 26)
    up, dn = np.r_[0, np.diff(H)], np.r_[0, -np.diff(Lo)]
    di = Z.wilder(np.where((up > dn) & (up > 0), up, 0.0), 14) - Z.wilder(np.where((dn > up) & (dn > 0), dn, 0.0), 14)
    keep = [C - e20, e20 - e50, C - e200, C - A.back(C, 20), C - A.back(C, 100), brk, macd - A.ema(macd, 9), di, C - A.ema(C, 120), C - A.back(C, 5)]
    return np.nan_to_num(np.sign(real(keep)))


def trades(m, B, ent, ex, stop=3.0, slip=0.0):
    B2 = {**B, "atr": B["atr"] * stop / 3}
    meta = []
    rows = A.run(m, B2, ent, ex, 1, 0, meta)
    return [(m.sym, r[0], 1, r[3] - 2 * slip * m.o[j] / (3 * B2["atr"][r[1]]), m.t[j], m.t[x], r[4]) for r, (j, x) in zip(rows, meta)]


def task(sym):
    m = R.R28.Mkt(sym)
    B = R.make_bars(m, "4h")
    V = votes(B)
    S = V.mean(axis=0)
    assert np.allclose(S, A.score(B))
    out = {}
    for th in (0.6, 0.8, 1.0):
        for xx in (0.4, 0.0, -0.4):
            out[f"in {th:g} out {xx:g}"] = trades(m, B, S >= th - 1e-9, S <= xx + 1e-9)
    for i, n in enumerate(VOTES):
        s = np.delete(V, i, 0).mean(axis=0)
        for th in (0.77, 1.0):
            out[f"in {1 if th == 1 else 0.8} without {n}"] = trades(m, B, s >= th - 1e-9, s <= 1e-9)
    for th in (0.8, 1.0):
        e, x = S >= th - 1e-9, S <= 1e-9
        out[f"in {th:g} stop 2 ATR"] = trades(m, B, e, x, 2.0)
        out[f"in {th:g} stop 4 ATR"] = trades(m, B, e, x, 4.0)
        out[f"in {th:g} 0.05% worse fills"] = trades(m, B, e, x, 3.0, 0.0005)
        out[f"in {th:g} new agreement only"] = trades(m, B, Z.onset(e), x)
    ms = SimpleNamespace(t=m.t + np.timedelta64(2, "h"), h=m.h, l=m.l, c=m.c, o=m.o, n=m.n)
    B2 = R.make_bars(ms, "4h")
    B2["t"] = m.t[B2["cut"]]
    S2 = A.score(B2)
    for th in (0.8, 1.0):
        out[f"in {th:g} bars shifted 2h"] = trades(m, B2, S2 >= th - 1e-9, S2 <= 1e-9)
    return out, Z.kelt(sym)


def main():
    with Pool(2) as p:
        parts = p.map(task, K.COINS)
    kel = K.frame([r for _, k in parts for r in k])
    kw = {p: K.curve(kel, p) for p in R.PER}
    L = ["Round 112 follow-up: crypto 4h analyst, buys. avg R (t) per period | alone, $ a week at the Keltner bot's worst drop | monthly corr with Keltner",
         "Keltner bot: " + " / ".join(f"{kel[kel.per == p].R.mean():+.2f}R ${kw[p][0]:+.1f}/wk drop ${kw[p][1]:,.0f}" for p in R.PER)]
    good = n = 0
    km = K.monthly(kel)
    for k in parts[0][0]:
        F = K.frame([r[:6] for o, _ in parts for r in o[k]])
        r = [R.st_(F[F.per == p].R) for p in R.PER]
        c = {p: K.curve(F, p) for p in R.PER}
        eq = [c[p][0] * kw[p][1] / c[p][1] for p in R.PER]
        fm = K.monthly(F)
        ix = km.index.union(fm.index)
        ok = all(x[1] > 0 for x in r)
        good, n = good + ok, n + 1
        L.append(f"  {k:32} " + " / ".join(f"{x[1]:+.2f} ({x[2]:+.1f}) n{x[0]}" for x in r) + " | " + " / ".join(f"${v:+.1f}" for v in eq)
                 + f" | {np.corrcoef(km.reindex(ix, fill_value=0), fm.reindex(ix, fill_value=0))[0, 1]:+.2f}{'' if ok else '  NOT all positive'}")
    L.append(f"Positive in all three periods: {good} of {n}")
    for k in ("in 0.8 out 0", "in 1 out 0"):
        F = K.frame([r[:6] for o, _ in parts for r in o[k]])
        x = F[F.per != "BUILD"].R.sort_values()
        mo = K.monthly(F)["2023-01":"2026-10"].reindex(pd.period_range("2023-01", "2026-10", freq="M"), fill_value=0)
        L.append(f"{k}: 2023-26 total {x.sum():+.1f}R, without best 5 trades {x[:-5].sum():+.1f}R; win {100 * (F.R > 0).mean():.0f}%; "
                 f"months at $33 a trade: up {100 * (mo > 0).mean():.0f}%, middle ${mo.median():+.0f}, average ${mo.mean():+.0f}, best ${mo.max():+.0f}, worst ${mo.min():+.0f}")
    mo = km["2023-01":"2026-10"].reindex(pd.period_range("2023-01", "2026-10", freq="M"), fill_value=0)
    L.append(f"Keltner bot: months at $33 a trade: up {100 * (mo > 0).mean():.0f}%, middle ${mo.median():+.0f}, average ${mo.mean():+.0f}, best ${mo.max():+.0f}, worst ${mo.min():+.0f}")
    print("\n".join(L))
    (A.OUT / "robust.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
