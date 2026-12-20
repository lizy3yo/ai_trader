"""Round 99 follow-up: do the crypto EMA-cross finalists add money on top of the crypto Keltner bots?

Plan: results/ROUND99_PLAN.md ("Follow-up plan"). Same engine and costs as tools/round99.py.
    python tools/round99b.py   -> results/round99/overlap.txt
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402

COINS = ["BTCUSD", "ETHUSD"]
FINAL = [("1h", 9, 21, "T", "long"), ("1h", 50, 200, "P", "both"), ("1h", 50, 200, "A", "both"),
         ("1h", 50, 200, "A", "long"), ("4h", 9, 21, "P", "long"), ("4h", 12, 26, "T", "long"),
         ("4h", 20, 50, "A", "both")]
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def keltner(m, B):
    """Live lt_keltner rule: close crosses above EMA24 + 2 x ATR24 (Wilder) -> buy next open; out at the next open
    after a close below EMA24; 3-ATR stop."""
    C, H, Lo, cut, nb = B["C"], B["H"], B["L"], B["cut"], B["nb"]
    Cs = pd.Series(C)
    pc = Cs.shift(1)
    tr = pd.concat([pd.Series(H) - pd.Series(Lo), (pd.Series(H) - pc).abs(), (pd.Series(Lo) - pc).abs()], axis=1).max(axis=1)
    a = tr.ewm(alpha=1 / 24, adjust=False).mean().to_numpy()
    mid = Cs.ewm(span=24, adjust=False).mean().to_numpy()
    hi = mid + 2 * a
    up = np.r_[False, (C[1:] > hi[1:]) & (C[:-1] <= hi[:-1])] & (np.arange(nb) >= 100)
    below = np.flatnonzero(C < mid)
    ent = np.flatnonzero(up)
    rows, k0 = [], 100
    while True:
        p = int(np.searchsorted(ent, k0))
        if p >= len(ent) or ent[p] + 1 >= nb:
            break
        k = int(ent[p])
        j = int(cut[k + 1])
        q = int(np.searchsorted(below, k, "right"))
        eb = int(below[q]) + 1 if q < len(below) else nb
        eod = eb >= nb
        end = m.n - 1 if eod else int(cut[eb])
        r1, x = R.sim(m, j, end, 1, 3 * a[k], None, 1.0, eod)
        rows.append((B["t"][k], 1, r1, j, x))
        xb = int(np.searchsorted(cut, x, "right")) - 1
        k0 = max(xb if x < end else eb - 1, k + 1)
    return rows


def task(sym):
    m = R.R28.Mkt(sym)
    B = {tf: R.make_bars(m, tf) for tf in ("1h", "4h")}
    out = {"KELT": [(sym, *r[:3], m.t[r[3]], m.t[r[4]]) for r in keltner(m, B["4h"])]}
    for tf, f, s, st, side in FINAL:
        meta = []
        rows = R.run_cfg(m, B[tf], f, s, st, side, meta)
        out[(tf, f, s, st, side)] = [(sym, B[tf]["t"][r[0]], r[1], r[2], m.t[j], m.t[x]) for r, (j, x) in zip(rows, meta)]
    return out


def frame(rows):
    d = pd.DataFrame(rows, columns=["sym", "t", "d", "R", "tin", "tout"])
    d["per"] = d.t.map(R.per_of)
    d["usd"] = d.R * R.DOL
    return d[d.per.notna()]


def curve(d, per):
    x = d[d.per == per].sort_values("tout")
    eq = x.usd.cumsum()
    dd = (eq - np.maximum.accumulate(np.r_[0.0, eq.to_numpy()])[1:]).min() if len(eq) else 0.0
    return x.usd.sum() / R.WEEKS[per], min(dd, 0.0)


def monthly(d):
    return d.groupby(pd.DatetimeIndex(d.tout).to_period("M")).usd.sum()


def overlap_mask(f, k):
    """True for finalist trades (any side) open at the same time as a Keltner trade on the same coin."""
    res = np.zeros(len(f), bool)
    for sym in COINS:
        fi = np.flatnonzero((f.sym == sym).to_numpy())
        kk = k[k.sym == sym]
        a0, a1 = f.tin.to_numpy()[fi][:, None], f.tout.to_numpy()[fi][:, None]
        b0, b1 = kk.tin.to_numpy()[None, :], kk.tout.to_numpy()[None, :]
        res[fi] = ((a0 < b1) & (b0 < a1)).any(axis=1)
    return res


def main():
    with Pool(2) as p:
        parts = p.map(task, COINS)
    K = frame([r for pt in parts for r in pt["KELT"]])
    say("Round 99 follow-up: crypto EMA-cross finalists vs the live crypto Keltner rule (BTC + ETH, $33 a trade at the stop)")
    say("Periods B = 2017-22, C = 2023-24, E = 2025-26. Drop = worst fall in closed-trade dollars inside the period.")
    say()
    kw = {p: curve(K, p) for p in R.PER}
    say("KELTNER alone        " + " | ".join(f"{p[:1]} {(K.per == p).sum() / R.YEARS[p]:3.0f}/yr ${kw[p][0]:+6.1f}/wk "
                                          f"drop ${kw[p][1]:+6.0f}" for p in R.PER))
    say()
    for cfg in FINAL:
        F = frame([r for pt in parts for r in pt[cfg]])
        name = f"{cfg[0]} {cfg[1]}/{cfg[2]} {cfg[3]} {cfg[4]}"
        say(f"== {name}")
        mk, mf = monthly(K), monthly(F)
        idx = mk.index.union(mf.index)
        mk, mf = mk.reindex(idx, fill_value=0), mf.reindex(idx, fill_value=0)
        cors = []
        for p, (a, b) in R.PER.items():
            sel = (idx >= pd.Period(a[:7], "M")) & (idx < pd.Period(b[:7], "M"))
            cors.append(np.corrcoef(mk[sel], mf[sel])[0, 1])
        ov = overlap_mask(F, K)
        lng = (F.d > 0).to_numpy()
        say(f"   monthly correlation with Keltner B / C / E: {cors[0]:+.2f} / {cors[1]:+.2f} / {cors[2]:+.2f}; "
            f"long trades open alongside a Keltner trade: {100 * ov[lng].mean():.0f}%")
        for p in R.PER:
            sel = (F.per == p).to_numpy()
            fw = curve(F, p)
            C = pd.concat([K, F])
            cw = curve(C, p)
            eq = cw[0] * (kw[p][1] / cw[1]) if cw[1] < 0 else np.nan
            new = F.R[sel & ~ov]
            say(f"   {p:5} alone ${fw[0]:+6.1f}/wk drop ${fw[1]:+6.0f} | not-overlapping trades {len(new):4d}, "
                f"{new.mean():+.3f}R (${new.mean() * R.DOL:+.2f}) | Keltner + this ${cw[0]:+6.1f}/wk drop ${cw[1]:+6.0f}"
                f" -> at Keltner's drop ${eq:+6.1f}/wk vs ${kw[p][0]:+6.1f}  {'MORE' if eq > kw[p][0] else 'less'}")
        adds = all(curve(pd.concat([K, F]), p)[0] * (kw[p][1] / curve(pd.concat([K, F]), p)[1]) > kw[p][0] for p in R.PER)
        say(f"   -> {'ADDS MONEY in all 3 periods' if adds else 'does NOT add money in all 3 periods'}")
        say()
    (R.OUT / "overlap.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
