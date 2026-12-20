"""Gold + major-forex search (plan: results/GOLD_FX_PLAN.md, written before any result).

  python tools/gold_fx_search.py build   -> results/goldfx/drift.csv, monthend.csv (BUILD + CHECK only)
  python tools/gold_fx_search.py exam    -> results/goldfx/exam.txt (finalists.csv only; once)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402

OUT = ROOT / "results/goldfx"
DRIFT = ["GOLD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "BTCUSD"]
USD_SIDE = {"EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "NZDUSD": -1, "USDJPY": 1, "USDCHF": 1, "USDCAD": 1}


def load_m1(sym):
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"]).sort_values("ny").drop_duplicates("ny")
    d = d[d.ny >= "2016-06-01"].reset_index(drop=True)
    d["sp"] = d.spread.astype(float) * float(econ["point"])
    return d


def hourly_grid(d):
    """Arrays [trade day x 24 hours after 17:00 NY]: open, high, low, close, spread at open / close."""
    sh = d.ny - pd.Timedelta(hours=17)
    day = sh.dt.normalize() + pd.Timedelta(days=1)          # trading day labelled by the date it ends
    hr = sh.dt.hour
    g = d.assign(day=day, hr=hr).groupby(["day", "hr"])
    agg = g.agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"),
                spo=("sp", "first"), spc=("sp", "last"), n=("open", "size"))
    agg = agg[agg.n >= 40]
    days = agg.index.get_level_values(0).unique().sort_values()
    G = {}
    for k in ("o", "h", "l", "c", "spo", "spc"):
        G[k] = agg[k].unstack().reindex(index=days, columns=range(24)).to_numpy()
    rng = np.nanmax(G["h"], axis=1) - np.nanmin(G["l"], axis=1)
    full = np.isfinite(G["o"]).sum(axis=1) >= 18
    rng[~full] = np.nan
    G["atr"] = pd.Series(rng).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    G["days"] = days.to_numpy()
    return G


def drift_trades(G, s, L, side, target):
    o, h, l, c, spo, spc, atr = (G[k] for k in ("o", "h", "l", "c", "spo", "spc", "atr"))
    n = len(o)
    R = np.full(n, np.nan)
    ok = np.isfinite(o[:, s]) & np.isfinite(c[:, s + L - 1]) & np.isfinite(atr) & (atr > 0)
    unit = 0.5 * atr
    if side > 0:
        entry = o[:, s] + spo[:, s]
    else:
        entry = o[:, s]
    stop = entry - side * (1.0 if target else 3.0) * unit
    tgt = entry + side * 2.0 * unit if target else None
    done = np.zeros(n, bool)
    for j in range(s, s + L):
        hj, lj = h[:, j], l[:, j]
        if side > 0:
            hit_s = ok & ~done & np.isfinite(lj) & (lj <= stop)
            px_s = np.minimum(stop, np.where(j > s, o[:, j], stop))
            R[hit_s] = (px_s[hit_s] - entry[hit_s]) / unit[hit_s]
            done |= hit_s
            if target:
                hit_t = ok & ~done & np.isfinite(hj) & (hj >= tgt)
                R[hit_t] = 2.0
                done |= hit_t
        else:
            ah, al = hj + spc[:, j], lj + spc[:, j]
            hit_s = ok & ~done & np.isfinite(ah) & (ah >= stop)
            px_s = np.maximum(stop, np.where(j > s, o[:, j] + spo[:, j], stop))
            R[hit_s] = (entry[hit_s] - px_s[hit_s]) / unit[hit_s]
            done |= hit_s
            if target:
                hit_t = ok & ~done & np.isfinite(al) & (al <= tgt)
                R[hit_t] = 2.0
                done |= hit_t
    last = c[:, s + L - 1]
    rest = ok & ~done
    if side > 0:
        R[rest] = (last[rest] - entry[rest]) / unit[rest]
    else:
        R[rest] = (entry[rest] - (last[rest] + spc[rest, s + L - 1])) / unit[rest]
    return R


def score(R, dates, periods):
    row = {}
    for p in periods:
        a, b = PERIODS[p]
        m = np.isfinite(R) & (dates >= np.datetime64(a)) & (dates < np.datetime64(b))
        for k, v in stats(R[m], dates[m]).items():
            row[f"{p}_{k}"] = v
    return row


def run_drift(periods=("build", "check"), only=None):
    rows = []
    for sym in DRIFT:
        G = hourly_grid(load_m1(sym))
        dates = G["days"]
        for s in range(24):
            for L in (2, 4, 6, 8):
                if s + L > 24:
                    continue
                for side in (1, -1):
                    for target in (False, True):
                        key = f"{sym} start+{s}h len {L}h {'long' if side > 0 else 'short'} {'2R target' if target else 'time exit'}"
                        if only is not None and key not in only:
                            continue
                        R = drift_trades(G, s, L, side, target)
                        ny_start = (17 + s) % 24
                        rows.append({"key": key, "market": sym, "ny_start": ny_start, "len": L, "side": side,
                                     "target": target, **score(R, dates, periods)})
        print(f"drift {sym} done", flush=True)
    return pd.DataFrame(rows)


def run_monthend(periods=("build", "check"), only=None):
    spx = load_m1("US500Cash").set_index("ny").close
    spx_daily_close = spx.between_time("15:55", "15:59").groupby(spx.between_time("15:55", "15:59").index.normalize()).last()
    rows = []
    variants = [("08:00", "11:00", 1), ("10:00", "11:00", 1), ("10:00", "10:59", 1), ("11:00", "15:00", -1)]
    trades = {v: [] for v in variants}
    for sym, usd in USD_SIDE.items():
        d = load_m1(sym).set_index("ny")
        dates = pd.DatetimeIndex(d.index.normalize().unique())
        bdays = dates[dates.dayofweek < 5]
        last_bd = pd.Series(bdays).groupby(pd.Series(bdays).dt.to_period("M")).max()
        rng = (d.high.groupby(d.index.normalize()).max() - d.low.groupby(d.index.normalize()).min())
        atr = rng.rolling(14, min_periods=10).mean().shift(1)
        for per, day in last_bd.items():
            prev_close = spx_daily_close[spx_daily_close.index < pd.Timestamp(per.start_time)]
            if not len(prev_close) or day not in atr.index or not np.isfinite(atr.loc[day]):
                continue
            pc = prev_close.iloc[-1]
            for (t0, t1, sgn) in variants:
                a, b = day + pd.Timedelta(t0 + ":00"), day + pd.Timedelta(t1 + ":00")
                sx = spx[(spx.index <= a) & (spx.index >= day)]
                w = d[(d.index >= a) & (d.index <= b)]
                if len(sx) == 0 or len(w) < 5:
                    continue
                mtd = sx.iloc[-1] / pc - 1
                if mtd == 0:
                    continue
                usd_dir = 1 if mtd > 0 else -1            # stocks up -> foreigners buy USD into the fix
                dpair = int(usd_dir * usd * sgn)
                unit = float(atr.loc[day])
                entry = w.open.iloc[0] + (w.sp.iloc[0] if dpair > 0 else 0.0)
                stop = entry - dpair * unit
                r = None
                for _, m in w.iterrows():
                    if dpair > 0 and m.low <= stop:
                        r = (min(stop, m.open) - entry) / unit
                        break
                    if dpair < 0 and m.high + m.sp >= stop:
                        r = (entry - max(stop, m.open + m.sp)) / unit
                        break
                if r is None:
                    ex = w.close.iloc[-1] + (w.sp.iloc[-1] if dpair < 0 else 0.0)
                    r = (ex - entry) * dpair / unit
                trades[(t0, t1, sgn)].append((day, sym, r))
        print(f"monthend {sym} done", flush=True)
    for v, tr in trades.items():
        key = f"month-end {v[0]}->{v[1]} {'with' if v[2] > 0 else 'against'} the hedge flow (7 pairs pooled)"
        if only is not None and key not in only:
            continue
        t = pd.DataFrame(tr, columns=["date", "sym", "R"])
        rows.append({"key": key, "market": "7 FX", **score(t.R.to_numpy(), t.date.to_numpy().astype("datetime64[ns]"), periods)})
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        dr = run_drift()
        dr.to_csv(OUT / "drift.csv", index=False)
        me = run_monthend()
        me.to_csv(OUT / "monthend.csv", index=False)
        g1 = dr[(dr.build_n >= 250) & (dr.build_avg >= 0.05) & (dr.build_td >= 3) & (dr.build_yrs_pos >= 4)]
        g2 = g1[(g1.check_avg >= 0.03) & (g1.check_td >= 1.5)]
        print(f"drift: {len(dr)} configs | G1 {len(g1)} | G1+G2 {len(g2)}")
        cols = ["key", "build_n", "build_avg", "build_td", "build_yrs_pos", "check_n", "check_avg", "check_td"]
        print(g2.sort_values("check_td", ascending=False)[cols].head(25).round(3).to_string())
        print(me[cols].round(3).to_string())
    elif cmd == "exam":
        fin = pd.read_csv(OUT / "finalists.csv").key.tolist()
        dr = run_drift(("build", "check", "exam"), only=set(fin))
        me = run_monthend(("build", "check", "exam"), only=set(fin))
        ex = pd.concat([dr, me])
        cols = ["key", "build_avg", "check_avg", "exam_n", "exam_avg", "exam_td", "exam_mo_pos"]
        txt = ex[cols].round(3).to_string()
        print(txt)
        (OUT / "exam.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
