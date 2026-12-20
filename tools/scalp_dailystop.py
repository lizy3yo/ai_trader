"""Scalping round 5: daily profit target / max loss add-on (plan: results/SCALP_DAILYSTOP_PLAN.md, before any result).

  python tools/scalp_dailystop.py score   -> results/scalp5/configs.csv (BUILD + CHECK, every setup x add-on)
  python tools/scalp_dailystop.py exam    -> results/scalp5/exam.txt (once, best 10 G1+G2 by CHECK t)
"""
from __future__ import annotations

import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SRC, OUT = ROOT / "results/scalp3", ROOT / "results/scalp5"
GATES = {"none": np.inf, "g10": 0.10, "g05": 0.05}
TS, LS = (np.inf, 1.0, 2.0, 3.0), (np.inf, 1.0, 2.0, 3.0)
P = {"build": (2017, 2023), "check": (2023, 2025), "exam": (2025, 2027)}


def tday(dates):
    return ((dates.astype("datetime64[m]") + np.timedelta64(7 * 60, "m")).astype("datetime64[D]")).astype(np.int64)


def keep_mask(day, R, T, L):
    if not np.isfinite(T) and not np.isfinite(L):
        return np.ones(len(R), bool)
    cs = np.cumsum(R)
    start = np.r_[0, np.flatnonzero(np.diff(day)) + 1]
    base = np.repeat(np.r_[0.0, cs[start[1:] - 1]], np.diff(np.r_[start, len(R)]))
    after = cs - base                                   # day's running result after each trade
    hit = (after >= T) | (after <= -L)
    h = hit.astype(np.int64)
    ch = np.cumsum(h)
    chb = np.repeat(np.r_[0, ch[start[1:] - 1]], np.diff(np.r_[start, len(R)]))
    before = ch - chb - h                               # hits earlier in the same day
    return before == 0


def quick(day, yr, R, period):
    a, b = P[period]
    m = (yr >= a) & (yr < b)
    r, d = R[m], day[m]
    n = len(r)
    if n < 20:
        return {"n": n}
    u, inv = np.unique(d, return_inverse=True)
    ds = np.bincount(inv, weights=r)
    sd = ds.std(ddof=1)
    td = ds.mean() / (sd / np.sqrt(len(ds))) if sd > 0 else 0.0
    yy = yr[m]
    uy, iy = np.unique(yy, return_inverse=True)
    ym = np.bincount(iy, weights=r) / np.bincount(iy)
    return {"n": n, "avg": float(r.mean()), "td": float(td), "yrs_pos": int((ym > 0).sum()), "per_day_R": float(ds.mean())}


def lists(f):
    sym = f.stem.split("_")[1]
    for r in pickle.load(open(f, "rb")):
        fam = r["key"][0]
        for gname, g in GATES.items():
            gm = r["ratio"] <= g if np.isfinite(g) else np.ones(len(r["R"]), bool)
            for side in ("both", "long", "short"):
                if fam == "hour_hold" and side != "both":
                    continue
                m = gm & (np.ones(len(r["R"]), bool) if side == "both" else (r["dir"] > 0 if side == "long" else r["dir"] < 0))
                yield sym, r["key"] + (gname, side), r["date"][m], r["R"][m].astype(float)


def score_list(sym, key, dates, R, periods=("build", "check")):
    o = np.argsort(dates, kind="stable")
    dates, R = dates[o], R[o]
    day = tday(dates)
    yr = dates.astype("datetime64[Y]").astype(int) + 1970
    rows = []
    for T in TS:
        for L in LS:
            k = keep_mask(day, R, T, L)
            row = {"market": sym, "key": str(key), "T": T, "L": L}
            for p in periods:
                for kk, v in quick(day[k], yr[k], R[k], p).items():
                    row[f"{p}_{kk}"] = v
            rows.append(row)
    return rows


def score_file(f):
    rows = []
    for sym, key, d, R in lists(f):
        rows += score_list(sym, key, d, R)
    print(f"scored {f.name}", flush=True)
    return rows


FAMS = ["orb_break", "orb_fade", "hour_hold", "pd_break", "pd_sweep_fade", "bigbar_cont", "bigbar_fade", "rsi2_fade",
        "boll_fade", "vwap_fade", "donchian"]


def gather(match):
    acc = {}
    for f in sorted(SRC.glob("trades_*.pkl")):
        for sym, key, d, R in lists(f):
            if match(key):
                acc.setdefault(key, ([], []))
                acc[key][0].append(d)
                acc[key][1].append(R)
    return {k: (np.concatenate(a), np.concatenate(b)) for k, (a, b) in acc.items()}


def score_pooled(fam):
    rows = []
    for key, (d, R) in gather(lambda k: k[0] == fam).items():
        rows += score_list("ALL", key, d, R)
    print(f"pooled {fam}", flush=True)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    files = sorted(SRC.glob("trades_*.pkl"))
    if cmd == "score":
        with Pool(6) as pool:
            parts = pool.map(score_file, files)
            parts += pool.map(score_pooled, FAMS)
        rows = [r for p in parts for r in p]
        df = pd.DataFrame(rows)
        df.to_csv(OUT / "configs.csv", index=False)
        g1 = df[(df.build_n >= 250) & (df.build_avg >= 0.05) & (df.build_td >= 3) & (df.build_yrs_pos >= 4)]
        g2 = g1[(g1.check_avg >= 0.03) & (g1.check_td >= 1.5)]
        L = [f"setup x add-on combinations {len(df):,} | G1 {len(g1)} | G1+G2 {len(g2)}"]
        base = df[~np.isfinite(df["T"]) & ~np.isfinite(df["L"])].set_index(["market", "key"])
        for (T, Lv), g in df.groupby(["T", "L"]):
            g = g.set_index(["market", "key"])
            j = g.join(base[["build_avg", "build_per_day_R"]], rsuffix="_base").dropna(subset=["build_avg", "build_avg_base"])
            flips = ((j.build_avg_base < 0) & (j.build_avg > 0)).sum()
            L.append(f"add-on target {T} / max loss {Lv}: median change per trade {np.median(j.build_avg - j.build_avg_base):+.4f}R, "
                     f"per day {np.median(j.build_per_day_R - j.build_per_day_R_base):+.4f}R | losing->winning {flips} of "
                     f"{(j.build_avg_base < 0).sum()} | G1 {int(g1.set_index(['market', 'key']).index.isin(g.index).sum()) if False else int(((g1['T'] == T) & (g1['L'] == Lv)).sum())}")
        cols = ["market", "key", "T", "L", "build_n", "build_avg", "build_td", "build_yrs_pos", "check_n", "check_avg", "check_td"]
        L.append("G1 by CHECK t (top 25):")
        L.append(g1.sort_values("check_td", ascending=False)[cols].head(25).round(3).to_string())
        txt = "\n".join(L)
        print(txt)
        (OUT / "score.txt").write_text(txt, encoding="utf-8")
        g2.sort_values("check_td", ascending=False).head(10).to_csv(OUT / "finalists.csv", index=False)
    elif cmd == "exam":
        fin = pd.read_csv(OUT / "finalists.csv")
        L = []
        if fin.empty:
            L.append("no finalists (nothing passed G1 + G2): no exam")
        for _, r in fin.iterrows():
            if r.market == "ALL":
                d, R = gather(lambda k, kk=r.key: str(k) == kk)[eval(r.key)]
            else:
                d = R = None
                for f in sorted(SRC.glob(f"trades_{r.market}_*.pkl")):
                    for sym, key, dd, RR in lists(f):
                        if str(key) == r.key:
                            d, R = dd, RR
            res = [x for x in score_list(r.market, r.key, d, R, ("exam",)) if x["T"] == r["T"] and x["L"] == r["L"]][0]
            L.append(f"{r.market} {r.key} T {r['T']} L {r['L']}: exam n {res.get('exam_n')} avg {res.get('exam_avg', np.nan):+.3f} "
                     f"t {res.get('exam_td', np.nan):+.1f}")
        txt = "\n".join(L)
        print(txt)
        (OUT / "exam.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
