"""Round 96: Bitcoin's US clock since the spot ETFs ("10 am dump", US-hours weakness). Plan: results/ROUND96_PLAN.md.

  python tools/round96.py   -> results/round96/results.txt
Today's XM costs (round 27 "today"); live bots untouched.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import round28 as R28  # noqa: E402

OUT = ROOT / "results/round96"
OUT.mkdir(parents=True, exist_ok=True)
DOL = 33.0
MIN = np.timedelta64(1, "m")
ERA0 = {"BTCUSD": np.datetime64("2024-01-11"), "ETHUSD": np.datetime64("2024-07-23")}
END = np.datetime64("2026-11-28")
# name: (entry minutes after midnight NY, hold minutes, side, weekdays allowed for the entry)
VERS = {"U1 sell 09:30-10:30": (570, 60, -1, (0, 1, 2, 3, 4)),
        "U2 sell 10:00-11:00": (600, 60, -1, (0, 1, 2, 3, 4)),
        "U3 sell 09:30-12:00": (570, 150, -1, (0, 1, 2, 3, 4)),
        "U4 sell 09:30-16:00": (570, 390, -1, (0, 1, 2, 3, 4)),
        "U5 buy 16:00-09:30": (960, 1050, 1, (0, 1, 2, 3))}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def at(t, when):
    """First minute at or after each time; -1 if none within 5 minutes."""
    j = np.searchsorted(t, when, "left")
    ok = j < len(t)
    jj = np.where(ok, j, 0)
    ok &= (t[jj] - when) <= 5 * MIN
    return np.where(ok, jj, -1)


def days_of(m, wd_ok, a, b):
    D = np.unique(m.t.astype("datetime64[D]"))
    D = D[(D >= a) & (D < b)]
    wd = (D.astype("int64") + 3) % 7                       # 0 = Monday
    return D[np.isin(wd, wd_ok)]


def run(m, D, start, hold, d, mult=1.0):
    t = m.t
    te = D.astype("datetime64[m]") + start * MIN
    J = at(t, te)
    X = at(t, te + hold * MIN)
    ok = (J >= 0) & (X > J)
    sp = m.sp * mult
    R = np.full(len(D), np.nan)
    for i in np.flatnonzero(ok):
        j, x = int(J[i]), int(X[i])
        a = m.atr[m.di[j]]
        if not np.isfinite(a) or a <= 0:
            continue
        px = m.o[j] + (sp[j] if d > 0 else 0.0)
        risk = 0.5 * a
        stop = px - d * risk
        if d > 0:
            hit = np.flatnonzero(m.l[j:x] <= stop)
        else:
            hit = np.flatnonzero(m.h[j:x] + sp[j:x] >= stop)
        if len(hit):
            k = j + int(hit[0])
            g = m.o[k] + (sp[k] if d < 0 else 0.0)
            fill = stop if k == j else (min(g, stop) if d > 0 else max(g, stop))
            xe = k
        else:
            fill = m.o[x] + (sp[x] if d < 0 else 0.0)
            xe = x
        sw = m.swap(j, xe, d, px) if mult > 0 else 0.0
        R[i] = ((fill - px) * d + sw) / risk
    return R


def st(r):
    r = r[np.isfinite(r)]
    if len(r) < 3:
        return len(r), np.nan, np.nan, np.nan
    return len(r), r.mean(), r.mean() / r.std(ddof=1) * np.sqrt(len(r)), (r > 0).mean()


def months(a, b):
    return (b - a).astype("timedelta64[D]").astype(float) / 30.44


def halfhour_table(m, a, b, lab):
    D = days_of(m, (0, 1, 2, 3, 4), a, b)
    rows = []
    for s in range(0, 1440, 30):
        te = D.astype("datetime64[m]") + s * MIN
        J, X = at(m.t, te), at(m.t, te + 30 * MIN)
        ok = (J >= 0) & (X > J)
        r = (m.o[X[ok]] / m.o[J[ok]] - 1) * 100
        dl = m.o[X[ok]] - m.o[J[ok]]
        rows.append((s, len(r), r.mean(), r.mean() / r.std(ddof=1) * np.sqrt(len(r)), dl.mean()))
    say(f"   {lab}: average move per half-hour (weekdays, New York clock; t in brackets; only |t| >= 2 shown)")
    say("     " + "  ".join(f"{s // 60:02d}:{s % 60:02d} {mu:+.3f}% (t {tt:+.1f}, ${dl:+.0f})"
                            for s, n, mu, tt, dl in rows if abs(tt) >= 2) or "     none")
    return rows


def main():
    res = {}
    for sym in ("BTCUSD", "ETHUSD"):
        m = R28.Mkt(sym)
        e0 = ERA0[sym]
        say(f"== {sym}  (ERA from {e0}, CONTROL 2017-2023; today's XM spread median "
            f"{np.median(m.sp[m.t >= e0]):.2f} = {np.median(m.sp[m.t >= e0] / m.c[m.t >= e0]) * 100:.3f}% of price)")
        for name, (s, hold, d, wd) in VERS.items():
            Dera = days_of(m, wd, e0, END)
            Dcon = days_of(m, wd, np.datetime64("2017-01-01"), np.datetime64("2024-01-01"))
            Re = run(m, Dera, s, hold, d)
            Rc = run(m, Dcon, s, hold, d)
            R15 = run(m, Dera, s, hold, d, 1.5)
            R0 = run(m, Dera, s, hold, d, 0.0)
            n, mu, tt, w = st(Re)
            yrs = {}
            for y in (2024, 2025, 2026):
                k = (Dera >= np.datetime64(f"{y}-01-01")) & (Dera < np.datetime64(f"{y + 1}-01-01"))
                yrs[y] = st(Re[k])
            mo = months(e0, END)
            line = (f"   {name}: ERA n {n} win {w * 100:.0f}% {mu:+.3f}R (t {tt:+.1f}) ${mu * DOL:+.2f} a trade, "
                    f"${np.nansum(Re) * DOL / mo:+.0f} a month | " +
                    " ".join(f"{y} {yrs[y][1]:+.3f}" for y in yrs) +
                    f" | CONTROL {st(Rc)[1]:+.3f}R (t {st(Rc)[2]:+.1f}) | no costs {st(R0)[1]:+.3f} | 1.5x {st(R15)[1]:+.3f}")
            say(line)
            res[(sym, name)] = dict(n=n, mu=mu, t=tt, yrs=yrs, r15=st(R15)[1], s=s, hold=hold, d=d, wd=wd, Dera=Dera)
        res[sym] = m
        halfhour_table(m, e0, END, f"{sym} ERA")
        halfhour_table(m, np.datetime64("2017-01-01"), np.datetime64("2024-01-01"), f"{sym} CONTROL 2017-23")
        say()
    # clock check + gate (BTCUSD)
    say("Gate (BTCUSD; ETH = same rule over its ETF era):")
    mb = res["BTCUSD"]
    passed = []
    for name in VERS:
        r = res[("BTCUSD", name)]
        base = r["n"] >= 300 and r["mu"] > 0 and r["t"] >= 2 and all(r["yrs"][y][1] > 0 for y in r["yrs"]) and r["r15"] > 0
        rank = None
        if base:
            avg = []
            for s2 in range(0, 1440, 30):
                avg.append((s2, np.nanmean(run(mb, r["Dera"], s2, r["hold"], r["d"]))))
            order = sorted(avg, key=lambda z: -z[1])
            rank = [z[0] for z in order].index(r["s"]) + 1
        eth = res[("ETHUSD", name)]["mu"]
        ok = base and rank is not None and rank <= 5 and eth > 0
        if ok:
            passed.append(name)
        say(f"   {name}: base {'ok' if base else 'fail'}" + (f", clock rank {rank} of 48" if rank else "") +
            f", ETH {eth:+.3f}R -> {'PASS' if ok else 'fail'}")
    say(f"   {len(passed)} of 5 pass" + (f": {passed}" if passed else ""))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
