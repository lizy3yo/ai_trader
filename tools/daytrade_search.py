"""Day-trade search, round 2 (plan: results/DAYTRADE_SEARCH_PLAN.md, written before any result).

  python tools/daytrade_search.py build   -> results/daytrade/configs.csv (BUILD + CHECK stats)
  python tools/daytrade_search.py exam    -> results/daytrade/exam.csv (finalists only; once)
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

OUT = ROOT / "results/daytrade"
SESS = {"US500Cash": (570, 955), "US100Cash": (570, 955), "US30Cash": (570, 955),
        "GER40Cash": (180, 685), "GOLD": (500, 805)}


def load(sym):
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"])
    d = d[d.ny >= "2016-10-01"].sort_values("ny").drop_duplicates("ny").reset_index(drop=True)
    s0, s1 = SESS[sym]
    mins = (d.ny.dt.hour * 60 + d.ny.dt.minute).to_numpy()
    d = d[(mins >= s0) & (mins < s1)].reset_index(drop=True)
    d["mins"] = d.ny.dt.hour * 60 + d.ny.dt.minute
    d["date"] = d.ny.dt.normalize()
    d["sp"] = d.spread.astype(float) * float(econ["point"])
    L = s1 - s0
    days = []
    for dt, g in d.groupby("date"):
        if len(g) < 0.8 * L:                   # skip half days / gaps
            continue
        off = (g.mins.to_numpy() - s0)
        days.append({"date": dt, "off": off, "o": g.open.to_numpy(float), "h": g.high.to_numpy(float),
                     "l": g.low.to_numpy(float), "c": g.close.to_numpy(float), "sp": g.sp.to_numpy(float),
                     "v": np.maximum(g.tick_volume.to_numpy(float), 1.0)})
    # session ranges, daily ATR (previous 14 sessions), noise sigma per minute offset (previous 14 sessions)
    rng = np.array([x["h"].max() - x["l"].min() for x in days])
    atr = pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    prev_rng = np.r_[np.nan, rng[:-1]]
    move = np.full((len(days), L), np.nan)
    for k, x in enumerate(days):
        mv = np.full(L, np.nan)
        mv[x["off"]] = np.abs(x["c"] / x["o"][0] - 1)
        move[k] = pd.Series(mv).ffill().to_numpy()
    sigma = pd.DataFrame(move).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    return days, atr, prev_rng, sigma, L


def close_trade(d, px_entry, x, k_exit, how, stop_px=None):
    """R in price terms for a trade exiting at minute k_exit ('open' of that minute, or 'close'), or at stop_px."""
    if stop_px is not None:
        px = stop_px
    elif how == "open":
        px = x["o"][k_exit] + (x["sp"][k_exit] if d < 0 else 0.0)
    else:
        px = x["c"][k_exit] + (x["sp"][k_exit] if d < 0 else 0.0)
    return (px - px_entry) * d


def run_from(x, k, d, unit, end, extra_stop=None):
    """Hold from minute k (enter at its open) to `end` (exit at that minute's close) with the 2R disaster stop
    (and an optional tighter stop price). Returns (pnl in price, exit minute)."""
    px = x["o"][k] + (x["sp"][k] if d > 0 else 0.0)
    stop = px - d * 2 * unit
    if extra_stop is not None:
        stop = max(stop, extra_stop) if d > 0 else min(stop, extra_stop)
    for j in range(k, end + 1):
        if d > 0 and x["l"][j] <= stop:
            return close_trade(d, px, x, j, "", min(stop, x["o"][j]) if j > k else stop), j
        if d < 0 and x["h"][j] + x["sp"][j] >= stop:
            return close_trade(d, px, x, j, "", max(stop, x["o"][j] + x["sp"][j]) if j > k else stop), j
    return close_trade(d, px, x, end, "close"), end


def noise(days, atr, sigma, step, mult):
    out = []
    for n, x in enumerate(days):
        if not np.isfinite(atr[n]) or atr[n] <= 0 or not np.isfinite(sigma[n]).any():
            continue
        unit, o0, off, c = 0.5 * atr[n], x["o"][0], x["off"], x["c"]
        vw = np.cumsum((x["h"] + x["l"] + c) / 3 * x["v"]) / np.cumsum(x["v"])
        cps = [k for k in range(len(off)) if (off[k] + 1) % step == 0 and off[k] + 1 < off[-1]]
        pos, ent_k, ent_px, stop = 0, None, None, None
        last = len(off) - 1
        k_prev = 0
        for k in cps:
            # disaster stop between checkpoints
            if pos:
                for j in range(k_prev + 1, k + 1):
                    if (pos > 0 and x["l"][j] <= stop) or (pos < 0 and x["h"][j] + x["sp"][j] >= stop):
                        sp_ = min(stop, x["o"][j]) if pos > 0 else max(stop, x["o"][j] + x["sp"][j])
                        out.append((x["date"], pos, (sp_ - ent_px) * pos / unit))
                        pos = 0
                        break
            k_prev = k
            sg = sigma[n][off[k]]
            if not np.isfinite(sg):
                continue
            up, lo = o0 * (1 + mult * sg), o0 * (1 - mult * sg)
            px = c[k]
            if pos > 0 and px < max(up, vw[k]) or pos < 0 and px > min(lo, vw[k]):
                out.append((x["date"], pos, close_trade(pos, ent_px, x, min(k + 1, last), "open") / unit))
                pos = 0
            if pos == 0 and k + 1 <= last and (px > up or px < lo):
                pos = 1 if px > up else -1
                ent_k = k + 1
                ent_px = x["o"][ent_k] + (x["sp"][ent_k] if pos > 0 else 0.0)
                stop = ent_px - pos * 2 * unit
        if pos:
            out.append((x["date"], pos, close_trade(pos, ent_px, x, last, "close") / unit))
    return out


def vbo(days, atr, prev_rng, kmul, stop_open):
    out = []
    for n, x in enumerate(days):
        if not (np.isfinite(atr[n]) and np.isfinite(prev_rng[n])) or atr[n] <= 0:
            continue
        unit, o0 = 0.5 * atr[n], x["o"][0]
        bl, sl = o0 + kmul * prev_rng[n], o0 - kmul * prev_rng[n]
        hit_l = np.flatnonzero(x["h"] + x["sp"] >= bl)
        hit_s = np.flatnonzero(x["l"] <= sl)
        jl = hit_l[0] if len(hit_l) else 10 ** 9
        js = hit_s[0] if len(hit_s) else 10 ** 9
        if jl == js == 10 ** 9 or jl == js:
            continue
        d, j = (1, jl) if jl < js else (-1, js)
        last = len(x["off"]) - 1
        px = max(bl, x["o"][j] + x["sp"][j]) if d > 0 else min(sl, x["o"][j])
        stop = px - d * 2 * unit
        if stop_open:
            stop = max(stop, o0) if d > 0 else min(stop, o0 + x["sp"][j])
        r = None
        for i in range(j + 1, last + 1):
            if d > 0 and x["l"][i] <= stop:
                r = (min(stop, x["o"][i]) - px)
                break
            if d < 0 and x["h"][i] + x["sp"][i] >= stop:
                r = (px - max(stop, x["o"][i] + x["sp"][i]))
                break
        if r is None:
            r = close_trade(d, px, x, last, "close")
        out.append((x["date"], d, r / unit))
    return out


def orb(days, atr, rmin):
    out = []
    for n, x in enumerate(days):
        if not np.isfinite(atr[n]) or atr[n] <= 0:
            continue
        unit, off = 0.5 * atr[n], x["off"]
        rk = np.flatnonzero(off < rmin)
        if len(rk) < rmin * 0.8:
            continue
        rh, rl = x["h"][rk].max(), x["l"][rk].min()
        last = len(off) - 1
        for k in range(rk[-1] + 1, last):
            if (off[k] + 1) % 5:
                continue
            if x["c"][k] > rh or x["c"][k] < rl:
                d = 1 if x["c"][k] > rh else -1
                pnl, _ = run_from(x, k + 1, d, unit, last, extra_stop=(rl if d > 0 else rh))
                out.append((x["date"], d, pnl / unit))
                break
    return out


def configs():
    for step in (30, 15):
        for mult in (1.0, 1.25):
            yield "noise_area", f"{step}m x{mult}", ("noise", step, mult)
    for k in (0.25, 0.5, 0.75):
        for so in (False, True):
            yield "vol_breakout", f"k {k}{' stop@open' if so else ''}", ("vbo", k, so)
    for r in (15, 30, 60):
        yield "orb_allday", f"{r}m", ("orb", r)


def run_market(sym, periods=("build", "check")):
    days, atr, prev_rng, sigma, L = load(sym)
    rows = []
    for fam, par, spec in configs():
        if spec[0] == "noise":
            tr = noise(days, atr, sigma, spec[1], spec[2])
        elif spec[0] == "vbo":
            tr = vbo(days, atr, prev_rng, spec[1], spec[2])
        else:
            tr = orb(days, atr, spec[1])
        if not tr:
            continue
        dates = np.array([t[0] for t in tr], dtype="datetime64[ns]")
        dirs = np.array([t[1] for t in tr])
        R = np.array([t[2] for t in tr], float)
        for side in ("both", "long", "short"):
            m = np.ones(len(R), bool) if side == "both" else (dirs > 0 if side == "long" else dirs < 0)
            row = {"market": sym, "family": fam, "params": par, "side": side}
            for p in periods:
                a, b = PERIODS[p]
                pm = m & (dates >= np.datetime64(a)) & (dates < np.datetime64(b))
                for kk, v in stats(R[pm], dates[pm]).items():
                    row[f"{p}_{kk}"] = v
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        dfs = []
        for s in SESS:
            df = run_market(s)
            dfs.append(df)
            g1 = df[(df.build_n >= 250) & (df.build_avg >= 0.05) & (df.build_td >= 3) & (df.build_yrs_pos >= 4)]
            g2 = g1[(g1.check_avg >= 0.03) & (g1.check_td >= 1.5)]
            print(f"{s}: {len(df)} configs, G1 {len(g1)}, G1+G2 {len(g2)}", flush=True)
        pd.concat(dfs).to_csv(OUT / "configs.csv", index=False)
    elif cmd == "exam":
        fin = pd.read_csv(OUT / "finalists.csv")
        key = ["market", "family", "params", "side"]
        rows = [run_market(s, ("build", "check", "exam")).merge(fin[fin.market == s][key], on=key) for s in fin.market.unique()]
        ex = pd.concat(rows)
        ex.to_csv(OUT / "exam.csv", index=False)
        print(ex[key + ["exam_n", "exam_avg", "exam_td", "exam_mo_pos"]].round(3).to_string())


if __name__ == "__main__":
    main()
