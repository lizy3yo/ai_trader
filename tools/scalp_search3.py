"""Scalping search round 3 (plan: results/SCALP_SEARCH_R3_PLAN.md, written before any result).

  python tools/scalp_search3.py trades [SYMBOL ...]  -> results/scalp3/trades_<sym>_<tf>.pkl (trade-level, all periods)
  python tools/scalp_search3.py score               -> results/scalp3/configs.csv (BUILD + CHECK only, per market + pooled)
  python tools/scalp_search3.py exam                -> results/scalp3/exam.csv (finalists.csv only; once)
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.scalp_search as S        # noqa: E402

import os
OUT = ROOT / os.environ.get("SCALP_OUT", "results/scalp3")
TFS = tuple(int(x) for x in os.environ.get("SCALP_TFS", "5,15").split(","))
RR = [(k, t) for k in (1.5, 2.5, 4.0) for t in (1.0, 1.5, 2.0)]
EX = [(2.5, None), (4.0, None)]
BB = [(1.5, 1.0), (1.5, 1.5), (2.5, 1.0)]
GATES = {"none": np.inf, "g10": 0.10, "g05": 0.05}


def trades(sym, tf):
    M = S.load(sym, tf)
    rows = []
    for fam, par, idx, dirs, Sd, xend, grid in S.families(M, RR, EX, BB):
        if len(idx) == 0:
            continue
        if grid and grid[0][0] == "own":
            tms = grid[0][1]
            Rv = np.full(len(idx), np.nan)
            for k_, (i, d, xe, s, tm) in enumerate(zip(idx, dirs, xend, Sd, tms)):
                r, _ = S.paths(M, [i], [d], [xe], [s], [(1.0, float(tm))])
                Rv[k_] = list(r.values())[0][0]
            ent = np.array([M["start5"][min(i + 1, len(M["start5"]) - 1)] for i in idx])
            Rd = {("own",): Rv}
        else:
            Rd, ent = S.paths(M, idx, dirs, xend, Sd, grid)
        ok = ent >= 0
        dates = M["t"][np.clip(ent, 0, None)]
        ratio = M["sp_bar"][idx] / M["atr5"][idx]
        for g, R in Rd.items():
            m = ok & np.isfinite(R)
            rows.append({"key": (fam, par, str(g), tf), "date": dates[m], "dir": np.asarray(dirs)[m],
                         "R": R[m].astype(np.float32), "ratio": ratio[m].astype(np.float32)})
    return rows


def score_one(date, R, period):
    a, b = S.PERIODS[period]
    m = (date >= np.datetime64(a)) & (date < np.datetime64(b))
    return S.stats(R[m], date[m])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "trades"
    if cmd == "trades":
        for sym in (sys.argv[2:] or S.UNIVERSE):
            for tf in TFS:
                f = OUT / f"trades_{sym.lower()}_{tf}.pkl"
                if f.exists():
                    continue
                rows = trades(sym, tf)
                pickle.dump(rows, open(f, "wb"))
                print(f"{sym} {tf}m: {len(rows)} keys, {sum(len(r['R']) for r in rows):,} trades", flush=True)
    elif cmd in ("score", "exam"):
        periods = ("build", "check") if cmd == "score" else ("build", "check", "exam")
        fin = pd.read_csv(OUT / "finalists.csv") if cmd == "exam" else None
        pooled = {}
        out = []
        for f in sorted(OUT.glob("trades_*.pkl")):
            sym = f.stem.split("_")[1]
            for r in pickle.load(open(f, "rb")):
                fam = r["key"][0]
                for gname, g in GATES.items():
                    gm = r["ratio"] <= g if np.isfinite(g) else np.ones(len(r["R"]), bool)
                    for side in ("both", "long", "short"):
                        if fam == "hour_hold" and side != "both":
                            continue
                        m = gm & (np.ones(len(r["R"]), bool) if side == "both" else (r["dir"] > 0 if side == "long" else r["dir"] < 0))
                        key = r["key"] + (gname, side)
                        pk = pooled.setdefault(key, {"date": [], "R": []})
                        pk["date"].append(r["date"][m])
                        pk["R"].append(r["R"][m])
                        if cmd == "exam" and not ((fin.market == sym) & (fin.key == str(key))).any():
                            continue
                        row = {"market": sym, "key": str(key), "family": fam, "params": r["key"][1], "grid": r["key"][2],
                               "tf": r["key"][3], "gate": gname, "side": side}
                        for p in periods:
                            for k, v in score_one(r["date"][m], r["R"][m].astype(float), p).items():
                                row[f"{p}_{k}"] = v
                        out.append(row)
            print(f"scored {f.name}", flush=True)
        for key, pk in pooled.items():
            if cmd == "exam" and not ((fin.market == "ALL") & (fin.key == str(key))).any():
                continue
            date = np.concatenate(pk["date"])
            R = np.concatenate(pk["R"]).astype(float)
            row = {"market": "ALL", "key": str(key), "family": key[0], "params": key[1], "grid": key[2], "tf": key[3],
                   "gate": key[4], "side": key[5]}
            for p in periods:
                for k, v in score_one(date, R, p).items():
                    row[f"{p}_{k}"] = v
            out.append(row)
        df = pd.DataFrame(out)
        if cmd == "score":
            df.to_csv(OUT / "configs.csv", index=False)
            g1 = df[(df.build_n >= 250) & (df.build_avg >= 0.05) & (df.build_td >= 3) & (df.build_yrs_pos >= 4)]
            g2 = g1[(g1.check_avg >= 0.03) & (g1.check_td >= 1.5)]
            print(f"configs {len(df)} (pooled {int((df.market == 'ALL').sum())}) | G1 {len(g1)} | G1+G2 {len(g2)}")
            cols = ["market", "family", "params", "grid", "tf", "gate", "side", "build_n", "build_avg", "build_td",
                    "build_yrs_pos", "check_n", "check_avg", "check_td", "check_per_day"]
            print(g2.sort_values("check_td", ascending=False)[cols].head(30).round(3).to_string())
        else:
            df.to_csv(OUT / "exam.csv", index=False)
            print(df[["market", "key", "exam_n", "exam_avg", "exam_td", "exam_mo_pos", "exam_per_day"]].round(3).to_string())


if __name__ == "__main__":
    main()
