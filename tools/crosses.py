"""FX crosses + 16 years of hourly data (plan: results/CROSSES_PLAN.md, written before any result).

  python tools/crosses.py   -> data/adaptive/cross_trades.pkl, results/crosses.txt
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats               # noqa: E402
from tools.ttc_rules import roll_w                 # noqa: E402
import tools.adaptive as AD                        # noqa: E402

CROSSES = ["EURGBP", "EURJPY", "EURCHF", "EURAUD", "EURCAD", "EURNZD", "GBPJPY", "GBPCHF", "GBPAUD", "GBPCAD", "GBPNZD",
           "AUDJPY", "AUDNZD", "AUDCAD", "AUDCHF", "NZDJPY", "NZDCAD", "NZDCHF", "CADJPY", "CADCHF", "CHFJPY"]
MAJORS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD"]
MARKETS = CROSSES + MAJORS
PER = {"build": ("2011-01-01", "2019-01-01"), "check": ("2019-01-01", "2023-01-01"), "exam": ("2023-01-01", "2027-01-01")}


def to_ny(t):
    ny = t.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    return ny.dt.tz_localize(None)


def add_atr(b):
    pc = b.c.shift(1)
    b["atr"] = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    return b


def load(sym):
    rel = sym == "GOLD"
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_h1.csv", parse_dates=["time"])
    d["t"] = to_ny(d.time)
    d = d.dropna(subset=["t"]).drop_duplicates("t").set_index("t").sort_index()
    if sym == "GOLD":
        d = d[d.index >= "2013-06-01"]
    pt = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())["point"]
    sp = d.spread.astype(float) * pt
    spr = sp / d.close if rel else sp
    rec = spr[spr.index >= "2023-01-01"]
    med = rec.groupby(rec.index.hour).median().reindex(range(24)).ffill().bfill()
    s = np.maximum(spr.to_numpy(), med.to_numpy()[d.index.hour]) * 1.1
    h1 = pd.DataFrame({"o": d.open, "h": d.high, "l": d.low, "c": d.close})
    h1["sp"] = s * h1.o.to_numpy() if rel else s
    g = h1.resample("4h")
    h4 = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "sp": g.sp.first(),
                       "n": g.c.count()}).dropna()
    h4 = h4[h4.n >= 3].drop(columns="n")
    dd = pd.read_csv(ROOT / f"data/{sym.lower()}_d1.csv", parse_dates=["time"])
    dd = dd[dd.time >= ("2013-06-01" if sym == "GOLD" else "2009-01-01")].set_index("time")
    D = pd.DataFrame({"o": dd.open, "h": dd.high, "l": dd.low, "c": dd.close})
    dsp = dd.spread.astype(float) * pt
    dsp = dsp / dd.close if rel else dsp
    dmed = float(med.loc[17])
    D["sp"] = np.maximum(dsp.to_numpy(), dmed) * 1.1 * (D.o.to_numpy() if rel else 1.0)
    return {"1h": add_atr(h1), "4h": add_atr(h4), "D": add_atr(D)}


def one_market(sym):
    e_ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    swl = e_["swap_long_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_long_points"] / e_["contract_size"]
    sws = e_["swap_short_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_short_points"] / e_["contract_size"]
    B = load(sym)
    rows = []
    for tf, b in B.items():
        econ = (swl, sws, float(b.c.iloc[-1]), sym == "GOLD")
        rw = roll_w(b.index, "FX")
        for name, el, xl, es, xs_, sm, cap in AD.library(b):
            for side, E, X, d in (("long", el, xl, 1), ("short", es, xs_, -1)):
                T = AD.sim(b, E, X, d, sm, cap, sym, econ, rw)
                if T is None or not len(T):
                    continue
                T2 = AD.sim(b, E, X, d, sm, cap, sym, econ, rw, sx=2.0)
                T = T.merge(T2[["entry", "R"]].rename(columns={"R": "R2"}), on="entry", how="left")
                T["sym"], T["key"] = sym, f"{tf} {name} {side}"
                rows.append(T)
    print("done", sym, flush=True)
    return pd.concat(rows)


def per_stats(T):
    out = {}
    for p, (a, z) in PER.items():
        S = T[(T.entry >= a) & (T.entry < z)]
        s = stats(S.R.to_numpy(float), S.entry.dt.normalize().to_numpy()) if len(S) else {"n": 0}
        out[p] = (s.get("n", 0), s.get("avg", np.nan) if len(S) >= 20 else (S.R.mean() if len(S) else np.nan),
                  s.get("td", np.nan), S.R2.mean() if len(S) else np.nan)
    return out


def money(S):
    s = stats(S.R.to_numpy(float), S.entry.dt.normalize().to_numpy())
    mo = S.groupby(S.entry.dt.to_period("M")).R.sum() * 10
    mo = mo.reindex(pd.period_range(mo.index.min(), mo.index.max(), freq="M"), fill_value=0)
    eq = mo.cumsum()
    yr = S.groupby(S.entry.dt.year).R.sum().round(1).to_dict()
    return (f"n {s['n']} ({s['n'] / len(mo):.1f}/mo) avg {s['avg']:+.3f}R t {s['td']:+.1f} | ${mo.mean():+.1f}/mo, worst month "
            f"${mo.min():+.0f}, worst drop ${(eq - eq.cummax()).min():+.0f}, months up {100 * (mo > 0).mean():.0f}% | R by year {yr}")


def main():
    with Pool(8) as pool:
        parts = pool.map(one_market, MARKETS)
    T = pd.concat(parts, ignore_index=True)
    T = T[T.entry >= "2011-01-01"]
    T.to_pickle(ROOT / "data/adaptive/cross_trades.pkl")
    L = [f"{len(T)} trades, {T.key.nunique()} entries x {T.sym.nunique()} markets", ""]
    L.append("== per market x entry: BUILD t>=3 (>=60 trades, double spread > 0) -> CHECK > 0, t>=1.5 -> EXAM > 0")
    nb = 0
    passed = []
    for (sym, key), G in T.groupby(["sym", "key"]):
        ps = per_stats(G)
        bn, bavg, bt, b2 = ps["build"]
        if not (bn >= 60 and np.isfinite(bt) and bt >= 3 and b2 > 0):
            continue
        nb += 1
        cn, cavg, ct, _ = ps["check"]
        en, eavg, et, _ = ps["exam"]
        okc = np.isfinite(cavg) and cavg > 0 and np.isfinite(ct) and ct >= 1.5
        oke = okc and np.isfinite(eavg) and eavg > 0
        flag = "PASS" if oke else ("check ok, exam FAIL" if okc else "check FAIL")
        L.append(f"   {sym:7s} {key:34s} build {bn:4d} {bavg:+.3f}R t {bt:+.1f} | check {cn:4d} {cavg:+.3f}R t {ct:+.1f} | "
                 f"exam {en:4d} {eavg:+.3f}R t {et:+.1f}  {flag}")
        if oke:
            passed.append((sym, key))
    L.append(f"   build survivors: {nb}; full passes: {len(passed)}")
    L.append("")
    L.append("== per entry pooled over the 21 crosses: BUILD t>=3 -> CHECK t>=2 -> EXAM > 0")
    C = T[T.sym.isin(CROSSES)]
    fam = []
    for key, G in C.groupby("key"):
        ps = per_stats(G)
        fam.append((key, ps))
    fam.sort(key=lambda x: -(x[1]["build"][2] if np.isfinite(x[1]["build"][2]) else -99))
    for key, ps in fam[:25]:
        (bn, bavg, bt, _), (cn, cavg, ct, _), (en, eavg, et, _) = ps["build"], ps["check"], ps["exam"]
        ok = bt >= 3 and ct >= 2 and cavg > 0 and eavg > 0
        L.append(f"   {key:34s} build {bn:5d} {bavg:+.3f}R t {bt:+.1f} | check {cn:5d} {cavg:+.3f}R t {ct:+.1f} | "
                 f"exam {en:5d} {eavg:+.3f}R t {et:+.1f}{'  FAMILY PASS' if ok else ''}")
        if ok:
            passed.append(("CROSSES", key))
    if passed:
        L.append("")
        L.append("== money view of passes ($10 risk a trade, 2011-2026)")
        for sym, key in passed:
            S = C[C.key == key] if sym == "CROSSES" else T[(T.sym == sym) & (T.key == key)]
            L.append(f"   {sym} {key}: {money(S)}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/crosses.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
