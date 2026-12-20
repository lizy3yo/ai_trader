"""Round 110: the risk-taker - proven rules plus adding to winners at 2-30% risk a trade, with real lot sizes.

Plan (written before any result): results/ROUND110_PLAN.md
    python tools/round110.py [fresh]   -> results/round110/results.txt (+ trades.pkl, not for git)
"""
from __future__ import annotations

import heapq
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round99 as R  # noqa: E402
import round105 as Z  # noqa: E402
import round109b as Q  # noqa: E402

OUT = R.ROOT / "results/round110"
OUT.mkdir(parents=True, exist_ok=True)
PACK = {"A": ("K4",), "B": ("K4", "ADD"), "C": ("K4", "ADD", "GB"), "D": ("S30",), "E": ("K4", "ADD", "GB", "S30")}
PNAME = {"A": "crypto trend", "B": "A + add to winners", "C": "B + gold bot", "D": "30-min add-on", "E": "everything"}
RISKS = (2, 5, 10, 15, 20, 30)
STARTS = (500.0, 1650.0)
POOLS = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-26": ("2023-01-01", "2026-11-26")}
SIMS, BLOCK = 2000, 56
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def kelt_add(m, B):
    """Keltner base trades and their +2 ATR add-on -> [(entry minute, exit minute, R, stop / price)] x 2."""
    C, H, Lo, cut, nb = B["C"], B["H"], B["L"], B["cut"], B["nb"]
    pc = np.r_[np.nan, C[:-1]]
    tr = np.fmax(H - Lo, np.fmax(np.abs(H - pc), np.abs(Lo - pc)))
    a = pd.Series(tr).ewm(alpha=1 / 24, adjust=False).mean().to_numpy()
    mid = pd.Series(C).ewm(span=24, adjust=False).mean().to_numpy()
    up = np.r_[False, (C[1:] > (mid + 2 * a)[1:]) & (C[:-1] <= (mid + 2 * a)[:-1])] & (np.arange(nb) >= 100)
    below = np.flatnonzero(C < mid)
    base, add, k0 = [], [], 0
    for k in np.flatnonzero(up):
        if k < k0 or k + 1 >= nb:
            continue
        j = int(cut[k + 1])
        q = int(np.searchsorted(below, k, "right"))
        eb = int(below[q]) + 1 if q < len(below) else nb
        eod = eb >= nb
        end = m.n - 1 if eod else int(cut[eb])
        px = m.o[j] + m.sp[j]
        r, x = R.sim(m, j, end, 1, 3 * a[k], None, 1.0, eod)
        base.append((j, x, r, 3 * a[k] / px))
        k0 = max(int(np.searchsorted(cut, x, "right")) - 1 if x < end else eb - 1, k + 1)
        hit = np.flatnonzero(C[k + 1:eb - 1] - px >= 2 * a[k])
        if len(hit):
            k2 = k + 1 + int(hit[0])
            j2 = int(cut[k2 + 1])
            if j2 < x:
                r2, x2 = R.sim(m, j2, end, 1, 3 * a[k2], None, 1.0, eod)
                add.append((j2, x2, r2, 3 * a[k2] / (m.o[j2] + m.sp[j2])))
    return base, add


def streams(sym):
    m = R.R28.Mkt(sym)
    T = pd.DatetimeIndex(m.t)
    last = float(m.c[-1])
    if sym == "GOLD":
        B = R.make_bars(m, "1h")
        rows = Z.goldbot()
        a = pd.Series(B["atr"], index=B["t"])
        return [("GB", sym, pd.Timestamp(i), pd.Timestamp(o), r, 3 * a[t] / m.o[np.searchsorted(m.t, i)], last)
                for _, t, _, r, i, o in rows]
    b4, a4 = kelt_add(m, R.make_bars(m, "4h"))
    _, a30 = kelt_add(m, Q.make_bars(m, "30m"))
    return [(s, sym, T[j], T[x], r, q, last) for s, v in (("K4", b4), ("ADD", a4), ("S30", a30)) for j, x, r, q in v]


def econ(sym):
    e = json.loads((R.ROOT / f"data/{sym.lower()}_econ.json").read_text())
    return e["tick_value"] / e["tick_size"], e["volume_min"], e["volume_step"]


def play(tr, start, risk):
    """tr: rows (entry, exit, R, $ risk of 1 lot, min lot, step) sorted by entry. Returns end, worst drop share, lowest, taken."""
    bal = peak = low = start
    dd, taken, openp = 0.0, 0, []
    for ent, ext, r, per_lot, vmin, step in tr:
        while openp and openp[0][0] <= ent:
            bal += heapq.heappop(openp)[1]
            peak, low = max(peak, bal), min(low, bal)
            dd = max(dd, 1 - bal / peak)
        if bal < 100:
            break
        want = bal * risk
        lots = math.floor(want / per_lot / step + 1e-9) * step
        if lots < vmin:
            if vmin * per_lot > 1.5 * want:
                continue
            lots = vmin
        taken += 1
        heapq.heappush(openp, (ext, r * lots * per_lot))
    while openp:
        bal += heapq.heappop(openp)[1]
        peak, low = max(peak, bal), min(low, bal)
        dd = max(dd, 1 - bal / peak)
    return max(bal, 0.0), min(dd, 1.0), low, taken


def year_odds(a):
    """2,000 one-year paths from 8-week blocks of one pool."""
    tr, t0, t1, seed = a
    rng = np.random.default_rng(seed)
    ent = np.array([x[0] for x in tr])
    nb = math.ceil(365 / BLOCK)
    paths = []
    for _ in range(SIMS):
        p = []
        for b, s in enumerate(rng.uniform(t0, t1 - BLOCK, nb)):
            i, k = np.searchsorted(ent, (s, s + BLOCK))
            off = b * BLOCK - s
            p += [(x[0] + off, x[1] + off, *x[2:]) for x in tr[i:k]]
        paths.append(p)
    out = {}
    for start in STARTS:
        for rk in RISKS:
            z = np.array([play(p, start, rk / 100) for p in paths])
            out[(start, rk)] = (np.median(z[:, 0]), (z[:, 0] >= 2 * start).mean(), (z[:, 0] < start).mean(),
                                (z[:, 2] < max(0.2 * start, 100)).mean(), np.median(z[:, 1]), z[:, 3].mean())
    return out


def main():
    f = OUT / "trades.pkl"
    if f.exists() and "fresh" not in sys.argv:
        d = pd.read_pickle(f)
    else:
        with Pool(3) as p:
            d = pd.DataFrame([r for part in p.map(streams, ["BTCUSD", "ETHUSD", "GOLD"]) for r in part],
                             columns=["stream", "sym", "tin", "tout", "R", "ratio", "last"])
        d.to_pickle(f)
    E = {s: econ(s) for s in ("BTCUSD", "ETHUSD", "GOLD")}
    z0 = pd.Timestamp("2017-01-01")
    d["a"], d["b"] = (d.tin - z0) / pd.Timedelta(days=1), (d.tout - z0) / pd.Timedelta(days=1)
    d["lot"] = [q * p * E[s][0] for q, p, s in zip(d.ratio, d["last"], d.sym)]
    d["vmin"], d["step"] = d.sym.map(lambda s: E[s][1]), d.sym.map(lambda s: E[s][2])
    d = d[np.isfinite(d.R) & np.isfinite(d.lot)].sort_values("a", kind="stable")
    say("Round 110: the risk-taker. Proven rules at bigger risk, compounding, real lot sizes at today's prices, today's XM costs")
    say("Average R a trade (2017-22 / 2023-24 / 2025-26), trades a year, $ the smallest lot risks at today's prices (median 2025-26):")
    d["per"] = d.tin.map(R.per_of)
    for (s, sym), g in d.groupby(["stream", "sym"]):
        rec = g[g.per == "EXAM"]
        say(f"  {s:4}{sym:7} " + " / ".join(f"{g[g.per == p].R.mean():+.2f}" for p in R.PER) + f"   {(g.per.notna()).sum() / 9.9:4.0f} a year"
            f"   ${(rec.lot * rec.vmin).median():.0f}")
    say()
    rowsof = lambda g: list(zip(g.a, g.b, g.R, g.lot, g.vmin, g.step))  # noqa: E731
    day = lambda x: (pd.Timestamp(x) - z0) / pd.Timedelta(days=1)  # noqa: E731
    jobs, names = [], []
    for i, (p, ss) in enumerate(PACK.items()):
        g = d[d.stream.isin(ss)]
        for k, (pool, (x, y)) in enumerate(POOLS.items()):
            jobs.append((rowsof(g[(g.a >= day(x)) & (g.a < day(y))]), day(x), day(y), 1100 + 10 * i + k))
            names.append((p, pool))
    with Pool(4) as pl:
        res = dict(zip(names, pl.map(year_odds, jobs, chunksize=1)))
    for start in STARTS:
        say(f"=================== start ${start:,.0f}: one-year odds (middle result | double | end down | bust | middle worst drop), by pool")
        best = None
        for p in PACK:
            g = d[d.stream.isin(PACK[p])]
            for rk in RISKS:
                q = [res[(p, pool)][(start, rk)] for pool in POOLS]
                rp = [play(rowsof(g[g.a >= day(x)]), start, rk / 100) for x in ("2023-01-01", "2025-01-01")]
                ok = all(v[3] <= 0.10 for v in q)
                w = min(v[0] for v in q)
                if ok and (best is None or w > best[0]):
                    best = (w, p, rk)
                say(f"  {p} {PNAME[p]:19} {rk:2d}% | " + " | ".join(
                    f"{pool} ${v[0]:7,.0f} x2 {100 * v[1]:3.0f}% down {100 * v[2]:3.0f}% bust {100 * v[3]:3.0f}% drop {100 * v[4]:3.0f}% n {v[5]:3.0f}"
                    for pool, v in zip(POOLS, q)) + " | replay 2023-> $" + f"{rp[0][0]:,.0f} (drop {100 * rp[0][1]:.0f}%)"
                    f" 2025-> ${rp[1][0]:,.0f} (drop {100 * rp[1][1]:.0f}%){'  ok' if ok else ''}")
        say(f"  CHOSEN by the rule: {best[1]} ({PNAME[best[1]]}) at {best[2]}% a trade" if best else "  CHOSEN: none")
        say()
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
