"""Round 142 reader. python results/round142/read.py"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools")); import round140 as Z
L, rng = [], np.random.default_rng(3); T = lambda s: np.datetime64(s); say = L.append
def cut(t, a, b): return t[(t.tin >= T(a)) & (t.tin < T(b))]
def line(n, q, mo, rn=None):
    r = 33 * q["r 5R"].to_numpy(); o = np.r_[0, np.cumsum(r)]; run = best = 0
    for v in r: run = run + 1 if v < 0 else 0; best = max(best, run)
    s = f"{n:34s} {len(r):4d} trades, wins {100 * np.mean(r > 0) if len(r) else 0:3.0f}%, total {r.sum():7,.0f}, ${r.sum() / mo:6.1f} a month, drop {(np.maximum.accumulate(o) - o).max():6,.0f}, losses in a row {best}"
    if rn is not None and len(rn) > 30 and len(r): z = 33 * rn[rng.integers(0, len(rn), (4000, len(r)))].sum(1); s += f" | random entries middle {np.median(z):5.0f}, as good {100 * (z >= r.sum()).mean():.0f}% (pool {len(rn)})"
    return s
def yr(q): return "      by year: " + " ".join(f"{y} {v:.0f}" for y, v in (33 * q["r 5R"]).groupby(pd.DatetimeIndex(q["t 5R"]).year).sum().items())
D = pickle.load(open(H / "m1.pkl", "rb")); t, rn = D["15m"]; w = Z.hours(t, "3-10"); V = {"BASE": t[Z.BASE], "BASE + F200": t[Z.BASE] & t.F200, "LOOSE + F200": t["AGAIN WICK 3"] & t.F200}
old = pickle.load(open(H.parents[1] / "results/round140/GOLD.pkl", "rb"))["15m"][0]; o1 = Z.book(old, old[Z.BASE] & Z.hours(old, "3-10"), "5R"); full = Z.book(t, V["BASE"] & w, "5R"); n1 = cut(full, "2017-01-01", "2027-01-01")
say(f"check 2017-26: old {len(o1)} trades ${33 * o1['r 5R'].sum():.0f}, new {len(n1)} trades ${33 * n1['r 5R'].sum():.0f}, same entry times {len(set(o1.tin) & set(n1.tin))}")
say("=== A. 15m, 2015-03 to 2016-12 (22 months), never used for this rule")
for k, v in V.items():
    q = Z.book(t, v & w, "5R"); a = cut(q, "2015-01-01", "2017-01-01"); p = rn[Z.hours(rn, "3-10") & (rn.tin < T("2017-01-01"))]["r 5R"].to_numpy(); say(line(k, a, 22, p)); say(yr(a)); say(line(f"   {k}, 2015 to Nov 2026", q, 141))
    late = cut(q, "2017-01-01", "2027-01-01")["r 5R"].to_numpy(); z = late[rng.integers(0, len(late), (20000, max(len(a), 1)))].sum(1); s = a["r 5R"].sum(); say(f"      {len(a)} trades drawn from its 2017-26 ones: middle ${33 * np.median(z):.0f}, lose money {100 * (z < 0).mean():.0f}%, this bad or worse {100 * (z <= s).mean():.0f}%")
say("--- same rule, other charts, 2015-16")
for tf in ("10m", "20m", "30m", "1h"): u, r = D[tf]; a = cut(Z.book(u, u[Z.BASE] & Z.hours(u, "3-10"), "5R"), "2015-01-01", "2017-01-01"); say(line(f"BASE {tf}", a, 22, r[Z.hours(r, "3-10") & (r.tin < T("2017-01-01"))]["r 5R"].to_numpy()))
say("--- every BASE trade 2015-16"); a = cut(full, "2015-01-01", "2017-01-01"); L += [f"   {str(x.tin)[:16]} NY {'buy ' if x.d > 0 else 'sell'} {x.px:8.2f} stop {x.dist:5.2f} away  {33 * x['r 5R']:6.0f}" for _, x in a.iterrows()]
G = pickle.load(open(H / "h1.pkl", "rb"))["1h"]; u, r = G; say("=== B. 1h chart from the hourly file")
for a0, b0, mo in (("2013-07-01", "2015-01-01", 18), ("2015-01-01", "2017-01-01", 24), ("2017-01-01", "2027-01-01", 119)): say(line(f"BASE {a0[:7]} to {b0[:7]}", cut(Z.book(u, u[Z.BASE] & Z.hours(u, "3-10"), "5R"), a0, b0), mo))
x = D["1h"][0]; say(line("   check: 1h from minutes 2017-26", cut(Z.book(x, x[Z.BASE] & Z.hours(x, "3-10"), "5R"), "2017-01-01", "2027-01-01"), 119))
u, r = pickle.load(open(H / "d1.pkl", "rb"))["1d"]; say("=== C. Daily chart")
for v in (Z.BASE, "AGAIN WICK 3"):
    q = Z.book(u, u[v], "5R")
    for a0, b0, mo in (("2002-01-01", "2017-01-01", 175), ("2017-01-01", "2027-01-01", 119)): say(line(f"{v} {a0[:4]} to {b0[:4]}", cut(q, a0, b0), mo))
print("\n".join(L)); (H / "results.txt").write_text("\n".join(L), encoding="utf-8")
