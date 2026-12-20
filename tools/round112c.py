"""Round 112 follow-up: should the crypto analyst check every hour? H4 (as built) vs H1 bars vs 4-hour votes re-asked hourly (ROLL).

    python tools/round112c.py   -> results/round112/hourly.txt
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
import round112 as A  # noqa: E402

MULTS = {"": 1, " 1.5x": 1.5}


def go(m, B, S):
    meta = []
    rows = A.run(m, B, S >= 1 - 1e-9, S <= 1e-9, 1, 0, meta)
    return [(m.sym, r[0], 1, r[3], m.t[j], m.t[x], r[4]) for r, (j, x) in zip(rows, meta)]


def task(sym):
    m = R.R28.Mkt(sym)
    B4, B1 = R.make_bars(m, "4h"), R.make_bars(m, "1h")
    out = {"H4": go(m, B4, A.score(B4)), "H1": go(m, B1, A.score(B1))}
    # ROLL: four sets of 4-hour candles, one per starting hour; each is read at the end of its own candles only
    end1 = B1["t"].astype("datetime64[h]") + np.timedelta64(1, "h")
    S, atr = np.full(B1["nb"], np.nan), np.full(B1["nb"], np.nan)
    for k in range(4):
        ms = SimpleNamespace(t=m.t + np.timedelta64(k, "h"), h=m.h, l=m.l, c=m.c, o=m.o, n=m.n)
        B = R.make_bars(ms, "4h")
        key = (B["t"] + np.timedelta64(7, "h")).astype("datetime64[h]").astype("int64") // 4 * 4 + 4 - 7 - k
        end = key.astype("datetime64[h]")
        i = np.searchsorted(end1, end)
        ok = (i < len(end1))
        ok[ok] &= end1[i[ok]] == end[ok]
        S[i[ok]], atr[i[ok]] = A.score(B)[ok], B["atr"][ok]
    s = np.where(np.isfinite(S), S, 0.5)                    # no reading this hour: neither in nor out
    s[:1100] = 0.5
    out["ROLL"] = go(m, {**B1, "atr": atr}, s)
    out["cover"] = float(np.isfinite(S).mean())
    return out


def main():
    with Pool(2) as p:
        parts = p.map(task, K.COINS)
    F = {k: K.frame([r[:6] for o in parts for r in o[k]]) for k in ("H4", "H1", "ROLL")}
    X = {k: K.frame([(*r[:3], r[6], *r[4:6]) for o in parts for r in o[k]]) for k in F}
    L = [f"Hours with a 4-hour reading in ROLL: {[round(o['cover'], 3) for o in parts]}", "$ = R x $33 a trade ($1,650 at 2%). Periods 2017-22 / 2023-24 / 2025-26"]
    base = {p: K.curve(F["H4"], p) for p in R.PER}
    for k, f in F.items():
        c = {p: K.curve(f, p) for p in R.PER}
        r = [R.st_(f[f.per == p].R) for p in R.PER]
        eq = [c[p][0] * base[p][1] / c[p][1] for p in R.PER]
        mo = K.monthly(f)["2023-01":"2026-10"].reindex(pd.period_range("2023-01", "2026-10", freq="M"), fill_value=0)
        L.append(f"{k:5} trades a year " + " / ".join(f"{v[0] / R.YEARS[p]:.0f}" for v, p in zip(r, R.PER)) + " | avg R (t) " + " / ".join(f"{v[1]:+.2f} ({v[2]:+.1f})" for v in r)
                 + " | 1.5x spread " + " / ".join(f"{X[k][X[k].per == p].R.mean():+.2f}" for p in R.PER) + " | $ a week " + " / ".join(f"{c[p][0]:+.1f}" for p in R.PER)
                 + " drop " + " / ".join(f"{c[p][1]:,.0f}" for p in R.PER) + " | $ a week at H4's drop " + " / ".join(f"{v:+.1f}" for v in eq)
                 + f" | wins {100 * (f.R > 0).mean():.0f}% | months 2023-26 up {100 * (mo > 0).mean():.0f}% middle ${mo.median():+.0f} average ${mo.mean():+.0f} best ${mo.max():+.0f} worst ${mo.min():+.0f}"
                 + ("" if k == "H4" else f" | better than H4 in all periods: {all(v > base[p][0] for v, p in zip(eq, R.PER))}"))
    print("\n".join(L))
    (A.OUT / "hourly.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
