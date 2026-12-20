"""Round 84: fix the losing stretches (diagnosis, trend gate, dead weight out, back to the $1,000 question).

Plan (written before any result): results/ROUND84_PLAN.md
    python tools/round84.py     -> results/round84/results.txt
"""
from __future__ import annotations

import itertools
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import income_system as IS  # noqa: E402
import round83 as R83  # noqa: E402

R29 = R83.R29
OUT = ROOT / "results/round84"
RISK = 33.0
PER = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-11-26")}
MKT = {"Gold trend": "gold", "S&P 500 dip-buyer": "us500cash", "Japan 225 pullback": "jp225cash", "ETH Keltner": "ethusd",
       "BTC Keltner": "btcusd", "US100 breakout": "us100cash", "US500 breakout": "us500cash", "Crypto leg BTC": "btcusd",
       "Crypto leg ETH": "ethusd", "Gold 30-min model": "gold"}
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def streams():
    tr = [(pd.Timestamp(ot), pd.Timestamp(ct), n, float(R)) for ot, ct, n, R, m2 in IS.EV if 1650 >= m2]
    for s, lab in (("BTCUSD", "Crypto leg BTC"), ("ETHUSD", "Crypto leg ETH")):
        D = pickle.load(open(ROOT / "results/round53/today" / f"sl_{s}.pkl", "rb"))
        tr += [(pd.Timestamp(x[1]), pd.Timestamp(x[4]), lab, float(x[3])) for x in D["res"]["SECOND-30M"]]
    m = R29.Mkt("GOLD")
    tr += [(a, b, n, R) for a, b, n, R, ml in R83.gold_model(m) if ml <= 1.5 * RISK]
    return sorted(tr, key=lambda x: x[0])


def eff_tables():
    E = {}
    for mk in set(MKT.values()):
        d = pd.read_csv(ROOT / f"data/{mk}_d1.csv", parse_dates=["time"]).set_index("time")["close"]
        d = d[~d.index.duplicated()]
        ch = d.diff().abs()
        E[mk] = {N: ((d - d.shift(N)).abs() / ch.rolling(N).sum()).shift(1) for N in (10, 20, 40)}   # known before the day
    return E


def er_at(E, mk, N, ts):
    s = E[mk][N]
    i = s.index.searchsorted(ts.normalize(), side="right") - 1
    return float(s.iloc[i]) if i >= 0 else np.nan


def stats(tr, a, b, size=RISK):
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    t = [x for x in tr if a <= x[1] < b]
    bd = pd.bdate_range(a, b - pd.Timedelta(days=1))
    s = pd.Series([x[3] * size for x in t], index=[R83.day_of(x[1]) for x in t]).groupby(level=0).sum() if t else pd.Series(dtype=float)
    daily = s.reindex(bd, fill_value=0.0)
    eq = daily.cumsum()
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq.to_numpy()])[1:]).min())
    day = float(daily.mean())
    return {"day": day, "dd": dd, "lost": abs(dd) / day if day > 0 else np.inf, "wm": float(daily.resample("ME").sum().min()),
            "n": len(t), "daily": daily}


def fmt(s):
    return f"${s['day']:+.2f} a day, worst month ${s['wm']:+,.0f}, worst drop ${s['dd']:+,.0f}, days lost {s['lost']:.0f}"


def diagnosis(tr, E):
    say("A. Diagnosis (all streams at $33 a trade, 2017-2026):")
    full = stats(tr, "2017-01-01", PER["2025-26"][1])
    daily = full["daily"]
    eq = daily.cumsum()
    peak = eq.cummax().clip(lower=0)
    dd = eq - peak
    used = np.zeros(len(eq), bool)
    names = sorted({x[2] for x in tr})
    for k in range(5):
        v = dd.to_numpy().copy()
        v[used] = 0
        bi = int(np.argmin(v))
        if v[bi] >= 0:
            break
        pi = int(np.flatnonzero(eq.to_numpy()[:bi + 1] >= peak.to_numpy()[bi] - 1e-9)[-1])
        rec = np.flatnonzero(eq.to_numpy()[bi:] >= peak.to_numpy()[bi])
        ri = bi + int(rec[0]) if len(rec) else len(eq) - 1
        used[pi:ri + 1] = True
        d0, d1, d2 = eq.index[pi], eq.index[bi], eq.index[ri]
        part = {n: sum(x[3] * RISK for x in tr if x[2] == n and d0 < R83.day_of(x[1]) <= d1) for n in names}
        worst = sorted(part.items(), key=lambda z: z[1])
        say(f"   {k + 1}. {str(d0)[:10]} -> bottom {str(d1)[:10]} ({(d1 - d0).days} days) -> back {str(d2)[:10] if len(rec) else 'not yet'}: "
            f"${v[bi]:,.0f}; streams: " + ", ".join(f"{n} ${p:+,.0f}" for n, p in worst))
    mo = pd.DataFrame({n: stats([x for x in tr if x[2] == n], "2017-01-01", PER["2025-26"][1])["daily"].resample("ME").sum() for n in names})
    c = mo.corr().to_numpy()
    iu = np.triu_indices(len(names), 1)
    tot = mo.sum(1)
    bad = tot <= tot.quantile(0.2)
    cb = mo[bad].corr().to_numpy()
    say(f"   Average monthly correlation between streams: all months {np.nanmean(c[iu]):+.2f}; worst 20% of months {np.nanmean(cb[iu]):+.2f}; "
        f"in the worst 20% of months {np.mean((mo[bad] < 0).sum(1)):.1f} of {len(names)} streams lose on average")
    # choppiness: average ER20 of the markets traded that day
    mks = sorted(set(MKT.values()))
    er = pd.DataFrame({mk: E[mk][20] for mk in mks}).sort_index().ffill()
    erd = er.reindex(daily.index, method="ffill").mean(1)
    b = daily.index < pd.Timestamp("2023-01-01")
    qs = np.nanquantile(erd[b], [0.2, 0.4, 0.6, 0.8])
    g = np.searchsorted(qs, erd.to_numpy(), side="right")
    for p, (a0, b0) in PER.items():
        s = (daily.index >= pd.Timestamp(a0)) & (daily.index < pd.Timestamp(b0))
        say(f"   {p} $ a day by market trendiness (choppy -> trending): " + " | ".join(
            f"{daily[s & (g == q)].mean():+.1f}" for q in range(5)))
    say("   Each stream's 2017-22 $ a day when its own market is choppy (20-day efficiency below its median) vs trending:")
    for n in names:
        mk = MKT[n]
        med = np.nanmedian(E[mk][20][(E[mk][20].index >= "2017-01-01") & (E[mk][20].index < "2023-01-01")])
        t = [x for x in tr if x[2] == n and pd.Timestamp("2017-01-01") <= x[0] < pd.Timestamp("2023-01-01")]
        lo = [x[3] for x in t if er_at(E, mk, 20, x[0]) < med]
        hi = [x[3] for x in t if er_at(E, mk, 20, x[0]) >= med]
        say(f"      {n:20s} choppy {len(lo)} tr {np.mean(lo) if lo else np.nan:+.3f}R | trending {len(hi)} tr {np.mean(hi) if hi else np.nan:+.3f}R")


def gate(tr, E, N, q, cut):
    return [x for x in tr if not (er_at(E, MKT[x[2]], N, x[0]) < cut[(MKT[x[2]], N, q)])]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tr = streams()
    E = eff_tables()
    say("Round 84: fix the losing stretches (plan: results/ROUND84_PLAN.md). All passed streams at $33 a trade; days lost = worst drop / $ a day.")
    say("")
    diagnosis(tr, E)
    say("")
    base = {p: stats(tr, *PER[p]) for p in PER}
    say("B. No fix: " + " || ".join(f"{p} {fmt(base[p])}" for p in PER))
    cut = {}
    for mk in set(MKT.values()):
        for N in (10, 20, 40):
            s = E[mk][N]
            v = s[(s.index >= "2017-01-01") & (s.index < "2023-01-01")].dropna()
            for q in (20, 40, 60):
                cut[(mk, N, q)] = float(np.percentile(v, q))
    say("   1. TREND GATE (2017-22 choice):")
    best, bscore = None, -np.inf
    for N, q in itertools.product((10, 20, 40), (20, 40, 60)):
        s = stats(gate(tr, E, N, q, cut), *PER["2017-22"])
        sc = s["day"] / abs(s["dd"]) if s["dd"] < 0 else np.inf
        say(f"      {N}-day, at or above the {q}th percentile: {fmt(s)}")
        if sc > bscore:
            best, bscore = (N, q), sc
    g1 = gate(tr, E, *best, cut)
    names = sorted({x[2] for x in tr})
    keep = []
    for n in names:
        t = [x for x in tr if x[2] == n]
        T = np.array([np.datetime64(x[1]) for x in t], "datetime64[ns]")
        R = np.array([x[3] for x in t])
        st = R83.R80.R79.R77.R28.pst(T, R, *R83.R80.R79.R77.PER["BUILD"])
        ok = st.get("n", 0) >= 3 and st["avg"] >= 0.05 and st["td"] >= 1.0
        say(f"      stream {n:20s} 2017-22: {st.get('n', 0)} tr, {st.get('avg', np.nan):+.3f}R, t {st.get('td', np.nan):.2f} -> {'keep' if ok else 'DROP'}")
        if ok:
            keep.append(n)
    g2 = [x for x in tr if x[2] in keep]
    g3 = [x for x in g1 if x[2] in keep]
    fixes = {f"1. trend gate {best[0]}-day >= {best[1]}th pct": g1, "2. dead weight out": g2, "3. both": g3}
    works = {}
    for lab, t in fixes.items():
        st = {p: stats(t, *PER[p]) for p in PER}
        ok = all(st[p]["lost"] < base[p]["lost"] and st[p]["day"] >= 0.8 * base[p]["day"] for p in ("2023-24", "2025-26"))
        say(f"   {lab}: " + " || ".join(f"{p} {fmt(st[p])}" for p in PER) + f" -> {'WORKS' if ok else 'does not work'}")
        if ok:
            works[lab] = t
    say("")
    say("C. Back to $1,000: the size at which the 2017-22 worst drop is $300, and what it makes:")
    for lab, t in [("no fix", tr)] + list(works.items()):
        s0 = stats(t, *PER["2017-22"])
        size = RISK * 300 / abs(s0["dd"])
        parts = []
        for p in PER:
            s = stats(t, *PER[p], size=size)
            parts.append(f"{p} ${s['day']:+.2f} a day (worst month ${s['wm']:+,.0f}, drop ${s['dd']:+,.0f})")
        say(f"   {lab}: ${size:.2f} a trade -> " + " | ".join(parts))
        size30 = RISK * 30 / stats(t, "2023-01-01", PER["2025-26"][1])["day"]
        s = stats(t, "2023-01-01", PER["2025-26"][1], size=size30)
        say(f"      for $30 a day in 2023-26 it needs ${size30:.0f} a trade -> 2023-26 worst drop ${s['dd']:+,.0f}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
