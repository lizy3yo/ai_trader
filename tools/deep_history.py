"""Deep-history check of the 28 gold / FX entries (plan: results/DEEP_HISTORY_PLAN.md, written before any result).

  python tools/deep_history.py   -> results/deep_history.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats               # noqa: E402
from tools.gold_web import load_m1                 # noqa: E402
from tools.ttc_rules import roll_w                 # noqa: E402
import tools.adaptive as AD                        # noqa: E402

F = ["GOLD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
FX = set(F[1:])
CUT = pd.Timestamp("2017-01-01")


def to_ny(t):
    ny = t.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    return ny.dt.tz_localize(None)


def spread_model(sym):
    """median recorded spread by NY hour, 2023-2026 (gold: as a share of price)."""
    m1 = load_m1(sym)
    m1 = m1[m1.index >= "2023-01-01"]
    if sym in FX:
        return m1.sp.groupby(m1.index.hour).median(), False
    return (m1.sp / m1.close).groupby(m1.index.hour).median(), True


def add_atr(b):
    pc = b.c.shift(1)
    b["atr"] = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    return b


def bars_old(sym, tf, spm, rel):
    if tf == "D":
        d = pd.read_csv(ROOT / f"data/{sym.lower()}_d1.csv", parse_dates=["time"])
        b = pd.DataFrame({"o": d.open, "h": d.high, "l": d.low, "c": d.close}).set_index(d.time)
        b = b[b.index >= "2001-01-01"]
        hr = np.full(len(b), 17)
    else:
        d = pd.read_csv(ROOT / f"data/{sym.lower()}_h1.csv", parse_dates=["time"])
        d["t"] = to_ny(d.time)
        d = d.dropna(subset=["t"]).drop_duplicates("t").set_index("t").sort_index()
        if sym == "GOLD":
            d = d[d.index >= "2013-06-01"]               # real hourly bars start in 2013
        b = pd.DataFrame({"o": d.open, "h": d.high, "l": d.low, "c": d.close})
        if tf == "4h":
            g = b.resample("4h")
            b = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "n": g.c.count()}).dropna()
            b = b[b.n >= 3].drop(columns="n")
        hr = b.index.hour
    s = spm.reindex(range(24)).ffill().bfill().to_numpy()[hr]
    b["sp"] = s * b.o.to_numpy() if rel else s
    return add_atr(b)


def run(sym, keys):
    spm, rel = spread_model(sym)
    e_ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    swl = e_["swap_long_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_long_points"] / e_["contract_size"]
    sws = e_["swap_short_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_short_points"] / e_["contract_size"]
    rows = []
    for tf in ("1h", "4h", "D"):
        b = bars_old(sym, tf, spm, rel)
        econ = (swl, sws, float(b.c.iloc[-1]), sym not in FX)
        rw = roll_w(b.index, sym)
        for name, el, xl, es, xs_, sm, cap in AD.library(b):
            for side, E, X, d in (("long", el, xl, 1), ("short", es, xs_, -1)):
                key = f"{tf} {name} {side}"
                if keys is not None and key not in keys:
                    continue
                T = AD.sim(b, E, X, d, sm, cap, sym, econ, rw)
                if T is None or not len(T):
                    continue
                T2 = AD.sim(b, E, X, d, sm, cap, sym, econ, rw, sx=2.0)
                T = T.merge(T2[["entry", "R"]].rename(columns={"R": "R2"}), on="entry", how="left")
                T["sym"], T["key"] = sym, key
                rows.append(T)
    print("done", sym, flush=True)
    return pd.concat(rows)


def tstat(T):
    if len(T) < 5:
        return np.nan
    return stats(T.R.to_numpy(float), T.entry.dt.normalize().to_numpy()).get("td", np.nan)


def main():
    N = pd.read_pickle(ROOT / "data/adaptive/trades.pkl")
    N = N[(N.entry >= "2017-01-01") & N.sym.isin(F)]
    N["p"] = np.select([N.entry < "2023-01-01", N.entry < "2025-01-01"], ["build", "check"], "exam")
    g = N.groupby(["sym", "key", "p"]).R.mean().unstack()
    n = N.groupby(["sym", "key"]).agg(cnt=("R", "count"), R=("R", "mean"), R2=("R2", "mean")).join(g)
    cand = n[(n.build > 0) & (n.check > 0) & (n.exam > 0) & (n.R2 > 0) & (n.cnt >= 60)]
    cset = set(cand.index)
    print(len(cand), "candidates")
    O = pd.concat([run(s, None) for s in F])
    O = O[O.entry < CUT]
    O.to_pickle(ROOT / "data/adaptive/old_trades.pkl")
    L = [f"candidates (2017-26 robust): {len(cand)}; old-era trades for all 102 entries x 8 markets: {len(O)}", ""]
    res = []
    for (sym, key), r in n.iterrows():
        o = O[(O.sym == sym) & (O.key == key)]
        res.append({"sym": sym, "key": key, "cand": (sym, key) in cset, "new_n": r.cnt, "new_R": r.R,
                    "old_n": len(o), "old_R": o.R.mean() if len(o) else np.nan, "old_R2": o.R2.mean() if len(o) else np.nan,
                    "old_t": tstat(o), "old_from": o.entry.min() if len(o) else pd.NaT})
    D = pd.DataFrame(res)
    D["old_pass"] = (D.old_n >= 30) & (D.old_R > 0) & (D.old_t >= 2) & (D.old_R2 > 0)
    L.append("== the 28 candidates before 2017")
    for r in D[D.cand].sort_values("old_t", ascending=False).itertuples():
        L.append(f"   {r.sym:7s} {r.key:34s} 2017-26: {int(r.new_n):4d} tr {r.new_R:+.3f}R | before 2017 (from "
                 f"{str(r.old_from)[:7]}): {r.old_n:4d} tr {r.old_R:+.3f}R t {r.old_t:+.1f} dbl {r.old_R2:+.3f}"
                 f"{'  <- PASSES BOTH' if r.old_pass else ''}")
    c, o = D[D.cand], D[~D.cand & (D.old_n >= 30)]
    L.append("")
    L.append(f"control: candidates' old-era avg R {c.old_R.mean():+.3f} (positive {100 * (c.old_R > 0).mean():.0f}%), "
             f"other entries {o.old_R.mean():+.3f} (positive {100 * (o.old_R > 0).mean():.0f}%); "
             f"old-era passes: candidates {int(c.old_pass.sum())}/{len(c)}, others {int(o.old_pass.sum())}/{len(o)}")
    win = D[D.cand & D.old_pass]
    if len(win):
        L.append("")
        L.append("== portfolio of entries passing both eras ($10 risk a trade)")
        A = pd.concat([O.merge(win[["sym", "key"]], on=["sym", "key"]),
                       N.drop(columns="p").merge(win[["sym", "key"]], on=["sym", "key"])])
        for lab, a, z in (("before 2017", "2000", "2017"), ("2017-2026", "2017", "2027"), ("gold bear 2013-15", "2013", "2016"),
                          ("2011-2026", "2011", "2027")):
            S = A[(A.entry >= a) & (A.entry < z)]
            if len(S) < 20:
                L.append(f"   {lab}: n {len(S)}")
                continue
            s = stats(S.R.to_numpy(float), S.entry.dt.normalize().to_numpy())
            mo = S.groupby(S.entry.dt.to_period("M")).R.sum() * 10
            mo = mo.reindex(pd.period_range(mo.index.min(), mo.index.max(), freq="M"), fill_value=0)
            eq = mo.cumsum()
            L.append(f"   {lab:18s} n {s['n']:5d} ({s['n'] / len(mo):4.1f}/mo) avg {s['avg']:+.3f}R t {s['td']:+.1f} | "
                     f"${mo.mean():+.0f}/mo, worst month ${mo.min():+.0f}, worst drop ${(eq - eq.cummax()).min():+.0f}, "
                     f"months up {100 * (mo > 0).mean():.0f}%")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/deep_history.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
