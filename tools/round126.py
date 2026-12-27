"""Round 126: the by-hand set (2 ATR stops) on a GFT 2 Step GOAT $100K, hour by hour, at higher risk. Plan: results/ROUND126_PLAN.md
    python tools/round126.py -> results/round126/results.txt, months.csv"""
import itertools
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round125 as Y  # noqa: E402
OUT = Y.ROOT / "results/round126"
G0 = pd.date_range("2017-01-01", "2026-12-01", freq="h")
ND = len(G0) // 24
RG, RC = (0, .0025, .005, .0075, .01), (0, .001, .002, .003, .005)
COMBO = [c for c in itertools.product(RG, RC) if any(c)]
START = [(d - G0[0]).days for d in pd.date_range("2017-01-01", "2025-11-01", freq="MS")]
TR = {}


def prep(slip):
    """Each trade: class (0 gold, 1 crypto), first hour, exit hour, hourly close and low in R, net R."""
    with Pool(3) as p:
        got = p.map(Y.trades, [(s, "ATR2") for s in Y.MK])
    out = []
    for (s, _), rows, path in got:
        for (a, b, _, r, q, dist), (h, c, low, hx, _) in zip(rows, path):
            r -= (0.07 / dist if s == "GOLD" else 0.0008 * q) + (slip if r < 0 else 0)
            x = int(np.clip(G0.searchsorted(pd.Timestamp(hx)), 0, len(G0) - 1))
            j = int(np.clip(G0.searchsorted(pd.Timestamp(a) + pd.Timedelta(hours=7), "right") - 1, 0, len(G0) - 1))
            v, w = np.zeros(x - j), np.zeros(x - j)
            if len(h) and x > j:
                k = np.clip(G0.searchsorted(pd.DatetimeIndex(h)), j, x - 1) - j
                v = pd.Series(c, index=k).groupby(level=0).last().reindex(range(x - j)).ffill().fillna(0).to_numpy()
                w = pd.Series(low, index=k).groupby(level=0).min().reindex(range(x - j)).to_numpy()
                w = np.where(np.isnan(w), v, w)
            out.append((int(s != "GOLD"), j, x, v, w, r, s))
    return sorted(out, key=lambda z: z[1])


def init(t):
    TR["t"], TR["j"], TR["c"] = t, np.array([z[1] for z in t]), {}


def build(d0, days):
    """Hourly balance, open result and open low per class for an account that starts on day d0 (only trades opened after that)."""
    if (d0, days) not in TR["c"]:
        n = min(days, ND - d0) * 24
        bal, op, lo, fl, last = np.zeros((2, n + 1)), np.zeros((2, n)), np.zeros((2, n)), np.zeros((2, n)), d0 * 24 + n
        ev = []
        for c, j, x, v, w, r, _ in TR["t"][np.searchsorted(TR["j"], d0 * 24):]:
            if j >= last:
                break
            a, b = j - d0 * 24, min(x - d0 * 24, n)
            op[c, a:b] += v[:b - a]
            lo[c, a:b] += w[:b - a]
            fl[c, a:b] += np.minimum(w[:b - a], 0)
            if x < last:
                bal[c, b] += r
                fl[c, b] += min(r, 0.0)                                          # the hour of the exit: a stopped trade was at its full loss
                ev.append((b // 24, c, r))
        TR["c"][d0, days] = np.cumsum(bal[:, :n], 1), op, lo, fl, ev
    return TR["c"][d0, days]


def daily(d0, days, rg, rc):
    bal, op, lo, fl, ev = build(d0, days)
    w = np.array([rg, rc])
    B, E = w @ bal, w @ (bal + op)
    low, f = np.minimum(w @ (bal + lo), E), w @ fl
    n = len(B) // 24
    q = np.arange(n) * 24
    ref = np.r_[0, np.maximum(B[q[1:] - 1], E[q[1:] - 1])]                       # 5 pm New York the day before
    mn = np.minimum.reduceat(low, q)
    cl = np.bincount([e[0] for e in ev], [w[e[1]] * e[2] for e in ev], n) if ev else np.zeros(n)
    return ref - mn, mn, cl, np.minimum.reduceat(f, q), [(e[0], w[e[1]] * e[2]) for e in ev]


def exam(d0, rg, rc):
    t = d0
    for target in (.08, .06):
        left = 730 - (t - d0)
        if left < 30 or t >= ND - 30:
            return "open", t
        fall, mn, cl, _, _ = daily(t, 730, rg, rc)
        bal, good = np.cumsum(cl), np.cumsum(cl >= .005 - 1e-12)
        bad = np.flatnonzero((fall >= .04) | (mn <= -.10))
        ok = np.flatnonzero((bal >= target - 1e-12) & (good >= 3))
        b, o = (bad[0] if len(bad) else 9999), (ok[0] if len(ok) else 9999)
        if b <= o and b < left:
            return "fail day" if fall[b] >= .04 else "fail total", t + b
        if o >= left:
            return "open", t + left
        t += int(o) + 1
    return "pass", t


def funded(d0, rg, rc):
    """12 months: (paid to the user as a part of the account, months, how it ended)."""
    fall, mn, cl, f, ev = daily(d0, 365, rg, rc)
    paid, out, last, n_pay, events, prof, cut = 0.0, 0.0, 0, 0, 0, 0, 0.0
    wins, by, inside = [], {}, False
    for d, v in ev:
        by.setdefault(d, []).append(v)
    bal = 0.0
    for d in range(len(cl)):
        if fall[d] >= .04:
            return paid, d / 30.44, "day"
        if mn[d] - out - cut <= -.10:
            return paid, d / 30.44, "total"
        if f[d] <= -.01 + 1e-12:
            events += not inside
            inside = True
        else:
            inside = False
        if events >= 4:
            return paid, d / 30.44, "guard"
        g = min(cl[d], .04)
        cut += cl[d] - g
        bal += g
        prof += g >= .005 - 1e-12
        wins += by.get(d, [])
        if d - last >= 14 and bal > 0 and prof >= 4 and wins and max(wins) >= -min(wins):
            a = min(bal, .06) if n_pay < 2 else bal
            paid += a * (.8, .6, .4, .2)[events] * .97
            bal, out, last, n_pay, prof, wins = bal - a, out + a, d, n_pay + 1, 0, []
    return paid, len(cl) / 30.44, "alive"


def job(d0):
    ex = {c: exam(d0, *c) for c in COMBO}
    fu = {c: funded(d0, *c) for c in COMBO}
    TR["c"].clear()
    return d0, ex, fu


def tab(res, era):
    E = [r for r in res if (r[0] < 6 * 365 + 1) == (era == 0)]
    ex = {c: (np.mean([r[1][c][0] == "pass" for r in E]), np.mean([r[1][c][0].startswith("fail") for r in E]), np.mean([r[1][c][0] == "fail day" for r in E]), np.median([(r[1][c][1] - r[0]) / 30.44 for r in E if r[1][c][0] == "pass"] or [99])) for c in COMBO}
    fu = {c: (np.mean([r[2][c][0] / max(r[2][c][1], .5) if r[2][c][2] == "alive" else r[2][c][0] / 12 for r in E]) * 1e5, np.mean([r[2][c][2] != "alive" for r in E]), np.median([r[2][c][0] / 12 for r in E]) * 1e5, "/".join(f"{100 * np.mean([r[2][c][2] == k for r in E]):.0f}" for k in ("day", "total", "guard"))) for c in COMBO}
    return ex, fu


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L, nm = [], lambda c: f"gold {100 * c[0]:.2f}% crypto {100 * c[1]:.1f}%"

    def say(s):
        print(s, flush=True)
        L.append(s)
    pick = None
    for slip in (0.0, .15):
        t = prep(slip)
        r = np.array([z[5] for z in t])
        say(f"=== {'STRESS, losers 0.15R worse' if slip else 'plain'}: {len(t)} trades, {r.sum():.0f}R after commission; {len(START)} starts")
        with Pool(6, init, (t,)) as p:
            res = p.map(job, START, chunksize=4)
        T = [tab(res, 0), tab(res, 1)]
        if not slip:
            good = [c for c in COMBO if T[0][0][c][0] >= .9]
            if not good:                                                         # the planned rule finds nothing: highest pass rate instead, said so in the log
                say("  PLAN RULE FAILS: no exam risk passes 90% of the 2017-22 starts; taking the highest pass rate instead (changed after seeing this)")
            e = min(good, key=lambda c: T[0][0][c][3]) if good else max(COMBO, key=lambda c: (T[0][0][c][0], -T[0][0][c][3]))
            f = max((c for c in COMBO if T[0][1][c][1] <= .05), key=lambda c: T[0][1][c][0])
            one = [max((c for c in COMBO if T[0][1][c][1] <= .05 and (c[1] == 0)), key=lambda c: T[0][1][c][0]), max((c for c in COMBO if T[0][1][c][1] <= .05 and (c[0] == 0)), key=lambda c: T[0][1][c][0])]
            pick = e, f, one
            init(t)                                                              # check: whole-history worst day against round 125
            say(f"  check: worst day at 1R a trade each {daily(0, ND, 1, 1)[0].max():.1f}R (round 125: 15.4R)")
            m = pd.DataFrame([(z[6], G0[z[2]], z[5]) for z in t], columns=["sym", "tout", "R"])
            m["y"], m["m"] = m.tout.dt.year, m.tout.dt.month
            m.groupby(["sym", "y", "m"]).R.agg(["sum", "size"]).round(3).reset_index().to_csv(OUT / "months.csv", index=False)
        for c in COMBO:
            a, b = T[0][0][c], T[1][0][c]
            u, v = T[0][1][c], T[1][1][c]
            say(f"  {nm(c):26} exam 2017-22 pass {100 * a[0]:3.0f}% fail {100 * a[1]:3.0f}% ({100 * a[2]:.0f} day) {a[3]:4.1f} mo | 2023-25 pass {100 * b[0]:3.0f}% fail {100 * b[1]:3.0f}% ({100 * b[2]:.0f} day) {b[3]:4.1f} mo || funded paid ${u[0]:5,.0f} lost {100 * u[1]:3.0f}% ({u[3]}) | ${v[0]:5,.0f} lost {100 * v[1]:3.0f}% ({v[3]}), middle ${u[2]:,.0f} / ${v[2]:,.0f}")
        say(f"  PICK on 2017-22: exam {nm(pick[0])}, funded {nm(pick[1])}; gold only {nm(pick[2][0])}, crypto only {nm(pick[2][1])}")
        for n, c in (("exam", pick[0]), ("funded", pick[1]), ("gold only", pick[2][0]), ("crypto only", pick[2][1])):
            say(f"    {n:11} {nm(c)}: pass {100 * T[0][0][c][0]:.0f} / {100 * T[1][0][c][0]:.0f}%, {T[0][0][c][3]:.1f} / {T[1][0][c][3]:.1f} months | funded ${T[0][1][c][0]:,.0f} / ${T[1][1][c][0]:,.0f} a month, lost {100 * T[0][1][c][1]:.0f} / {100 * T[1][1][c][1]:.0f}%")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
