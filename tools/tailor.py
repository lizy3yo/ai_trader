"""Tailored-from-scratch rule miner (plan: results/TAILOR_PLAN.md, written before any result).

  python tools/tailor.py   -> results/tailor/report.txt
"""
from __future__ import annotations

import pickle
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats      # noqa: E402

FEATS = ["r1", "r2", "r4", "r8", "r16", "r48", "dopen", "dpdh", "dpdl", "dpos", "z20", "rsi2", "rsi14", "atrr", "volr",
         "spr", "hour", "dow", "x_spx1", "x_spx4", "x_usd1", "x_usd4", "x_gold1", "x_btc1"]
HS = (2, 4, 8)
NB = 5
OUT = ROOT / "results/tailor"


def bins(x, cuts):
    b = np.searchsorted(cuts, x, side="right")
    b[~np.isfinite(x)] = -1
    return b


def mine(df, past):
    """returns list of rules sorted by past t: (t, n, avg, feats, cells, side, H)."""
    cand = []
    codes = {}
    for f in FEATS:
        x = df[f].to_numpy(float)
        xp = x[past & np.isfinite(x)]
        if len(np.unique(xp)) < NB:
            continue
        cuts = np.unique(np.quantile(xp, np.linspace(0, 1, NB + 1)[1:-1]))
        codes[f] = bins(x, cuts)
    fs = list(codes)
    for H in HS:
        y = df[f"y{H}"].to_numpy(float)
        ok = past & np.isfinite(y) & np.isfinite(df.spr.to_numpy(float))
        for side in (1, -1):
            v = (side * y - df.spr.to_numpy(float)) / 1.5
            groups = [((f,), codes[f]) for f in fs] + [((a, b), np.where((codes[a] >= 0) & (codes[b] >= 0),
                                                                          codes[a] * NB + codes[b], -1)) for a, b in combinations(fs, 2)]
            for key, cell in groups:
                m = ok & (cell >= 0)
                c = cell[m]
                ncell = NB ** len(key)
                n = np.bincount(c, minlength=ncell)
                s1 = np.bincount(c, weights=v[m], minlength=ncell)
                s2 = np.bincount(c, weights=v[m] ** 2, minlength=ncell)
                with np.errstate(invalid="ignore", divide="ignore"):
                    mu = s1 / n
                    sd = np.sqrt(np.maximum(s2 / n - mu ** 2, 1e-12))
                    t = mu / sd * np.sqrt(n)
                for k in np.flatnonzero((n >= 300) & np.isfinite(t) & (t > 2)):
                    cand.append((float(t[k]), int(n[k]), float(mu[k]), key, k, side, H))
    cand.sort(key=lambda r: -r[0])
    return cand, codes


def signals(df, codes, rule):
    _, _, _, key, k, side, H = rule
    if len(key) == 1:
        cell = codes[key[0]]
    else:
        a, b = key
        cell = np.where((codes[a] >= 0) & (codes[b] >= 0), codes[a] * NB + codes[b], -1)
    return (cell == k) & np.isfinite(df[f"y{H}"].to_numpy(float))


def trades(df, codes, rule):
    _, _, _, key, k, side, H = rule
    sig = signals(df, codes, rule)
    pos = df.pos.to_numpy()
    v = (side * df[f"y{H}"].to_numpy(float) - df.spr.to_numpy(float)) / 1.5
    out, busy = [], -1
    for i in np.flatnonzero(sig):
        if pos[i] <= busy:
            continue
        out.append((df.index[i].normalize(), v[i]))
        busy = pos[i] + H
    return pd.DataFrame(out, columns=["date", "m"])


def summ(t):
    if len(t) < 20:
        return f"n {len(t)}", {}
    s = stats(t.m.to_numpy(float), t.date.to_numpy())
    mo = t.date.dt.to_period("M").nunique()
    return f"n {s['n']:5d} ({s['n'] / mo:5.1f}/mo) avg {s['avg']:+.3f}R t {s['td']:+5.1f} months up {100 * s['mo_pos']:3.0f}%", s


def rname(r):
    t, n, mu, key, k, side, H = r
    cells = [k] if len(key) == 1 else [k // NB, k % NB]
    return f"{'LONG' if side > 0 else 'SHORT'} {H * 30}min when " + " & ".join(f"{f} bin {c + 1}/5" for f, c in zip(key, cells))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    B = pickle.load(open(ROOT / "data/ml/bars.pkl", "rb"))
    L, allp, alle = [], [], []
    for sym, b in B.items():
        df = b[b.dec].copy()
        df["pos"] = np.flatnonzero(b.dec.to_numpy())
        past = np.asarray(df.index < "2025-01-01")
        cand, codes = mine(df, past)
        if not cand:
            L.append(f"{sym}: no rule")
            continue
        top = cand[:5]
        L.append(f"== {sym}: {len(cand):,} rules with past t > 2; best: {rname(top[0])} (past per-trade t {top[0][0]:.1f})")
        for lab, rules in (("best rule", top[:1]), ("top 5 rules", top)):
            T = pd.concat([trades(df, codes, r) for r in rules])
            tp, te = T[T.date < "2025-01-01"], T[T.date >= "2025-01-01"]
            sp, _ = summ(tp)
            se, _ = summ(te)
            L.append(f"   {lab:11s} PAST 2017-24: {sp} | UNSEEN 2025-26: {se}")
            if lab == "top 5 rules":
                allp.append(tp.assign(sym=sym))
                alle.append(te.assign(sym=sym))
    P, E = pd.concat(allp), pd.concat(alle)
    for lab, T in (("PAST 2017-24", P), ("UNSEEN 2025-26", E)):
        txt, s = summ(T)
        mo = T.groupby(T.date.dt.to_period("M")).m.sum() * 10
        L.append(f"ALL MARKETS top-5 {lab}: {txt} | $500 at $10 a trade: average ${mo.mean():+.0f}/month, worst ${mo.min():+.0f}, "
                 f"best ${mo.max():+.0f}")
    txt = "\n".join(L)
    print(txt)
    (OUT / "report.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
