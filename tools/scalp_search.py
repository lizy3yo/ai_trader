"""Scalping search (plan: results/SCALP_SEARCH_PLAN.md, written before any result).

  python tools/scalp_search.py build [SYMBOL ...]  -> results/scalp/configs_<symbol>.csv  (BUILD + CHECK stats only)
  python tools/scalp_search.py exam                -> results/scalp/exam.csv (finalists only; run once)

Signals on 5-minute bars built from XM 1-minute bars (New York time); exits checked minute by minute with XM's
recorded spread (buy at ask, sell at bid; stop first when stop and target fall in the same minute); every trade is flat
by 16:55 NY. Many stop/target settings are scored from one pass over each trade's path (running max excursions).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/scalp"
INDEX = {"US500Cash", "US100Cash", "US30Cash", "GER40Cash"}
UNIVERSE = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD",
            "GOLD", "BTCUSD", "ETHUSD", "US500Cash", "US100Cash", "US30Cash", "GER40Cash"]
UL_K = {"EURUSD": 0.55, "GBPUSD": 0.54, "USDJPY": 0.52, "USDCHF": 0.58, "USDCAD": 0.58, "AUDUSD": 0.58, "NZDUSD": 0.72,
        "GOLD": 0.55, "SILVER": 0.71, "BTCUSD": 0.375, "ETHUSD": 0.63, "US500Cash": 0.81, "US100Cash": 0.68,
        "US30Cash": 0.67, "US2000Cash": 0.55, "GER40Cash": 0.70, "UK100Cash": 0.74, "FRA40Cash": 0.79, "EU50Cash": 0.70,
        "JP225Cash": 0.67, "HK50Cash": 0.73, "AUS200Cash": 0.70, "CA60Cash": 0.70}
PERIODS = {"build":("2017-01-01", "2023-01-01"), "check": ("2023-01-01", "2025-01-01"), "exam": ("2025-01-01", "2027-01-01")}


# ------------------------------------------------------------------ data
def load(sym: str, tf: int = 5) -> dict:
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"])
    d = d[d.ny >= "2016-12-01"].sort_values("ny").drop_duplicates("ny").reset_index(drop=True)
    sp = d.spread.to_numpy(float) * float(econ["point"])
    if os.environ.get("SPREAD_UL") == "1":            # XM Ultra Low account (results/ULTRA_LOW_PLAN.md)
        sp = sp * UL_K[sym]
    t = d.ny
    M = {"sym": sym, "tf": tf, "t": t.to_numpy(), "o": d.open.to_numpy(float), "h": d.high.to_numpy(float), "l": d.low.to_numpy(float),
         "c": d.close.to_numpy(float), "sp": sp, "v": d.tick_volume.to_numpy(float),
         "mins": (t.dt.hour * 60 + t.dt.minute).to_numpy(), "day": t.dt.normalize().to_numpy()}
    # 16:55 NY flat: index of the last minute before 16:55 for each trade start -> precompute per-minute cutoff
    flat = t.dt.normalize() + pd.Timedelta(hours=16, minutes=55)
    flat = flat.where(t < flat, flat + pd.Timedelta(days=1))
    M["flat_idx"] = np.searchsorted(M["t"], flat.to_numpy()) - 1
    # 5-minute bars
    g = d.set_index("ny")
    b5 = g[["open", "high", "low", "close"]].resample(f"{tf}min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    M["t5"] = b5.index.to_numpy()
    M["o5"], M["h5"], M["l5"], M["c5"] = (b5[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    M["start5"] = np.searchsorted(M["t"], M["t5"])                 # first minute of each 5-min bar
    pc = np.r_[np.nan, M["c5"][:-1]]
    tr = np.nanmax(np.vstack([M["h5"] - M["l5"], np.abs(M["h5"] - pc), np.abs(M["l5"] - pc)]), axis=0)
    M["atr5"] = pd.Series(tr).rolling(14).mean().to_numpy()
    t5 = pd.DatetimeIndex(M["t5"])
    M["mins5"] = (t5.hour * 60 + t5.minute).to_numpy()
    M["day5"] = t5.normalize().to_numpy()
    # completed 1-hour bars: EMA(50) side and ATR(14)
    h1 = g[["high", "low", "close"]].resample("60min", label="left", closed="left").agg(
        {"high": "max", "low": "min", "close": "last"}).dropna()
    e50 = h1.close.ewm(span=50, adjust=False).mean()
    side = np.sign(h1.close - e50).to_numpy()
    side[:50] = 0
    pc1 = h1.close.shift()
    tr1 = np.maximum(h1.high - h1.low, np.maximum((h1.high - pc1).abs(), (h1.low - pc1).abs()))
    atr1 = tr1.rolling(14).mean().to_numpy()
    end1 = (h1.index + pd.Timedelta("60min")).to_numpy()
    k = np.searchsorted(end1, M["t5"] + np.timedelta64(tf, "m"), side="right") - 1   # completed by the bar's close
    M["trend5"] = np.where(k >= 0, side[np.clip(k, 0, None)], 0)
    M["atr1_5"] = np.where(k >= 0, atr1[np.clip(k, 0, None)], np.nan)
    # previous NY-day high/low per 5-min bar
    dd = pd.DataFrame({"day": M["day5"], "h": M["h5"], "l": M["l5"]}).groupby("day").agg(h=("h", "max"), l=("l", "min"))
    prev = dd.shift(1)
    M["pdh5"] = prev.h.reindex(M["day5"]).to_numpy()
    M["pdl5"] = prev.l.reindex(M["day5"]).to_numpy()
    # daily VWAP (from 00:00 NY) on minutes, sampled at each 5-min close
    tp = (M["h"] + M["l"] + M["c"]) / 3
    vv = np.maximum(M["v"], 1.0)
    dfv = pd.DataFrame({"day": M["day"], "pv": tp * vv, "v": vv})
    cpv = dfv.groupby("day").pv.cumsum().to_numpy()
    cv = dfv.groupby("day").v.cumsum().to_numpy()
    vwap_m = cpv / cv
    last_min = np.clip(np.r_[M["start5"][1:], len(M["t"])] - 1, 0, len(M["t"]) - 1)
    M["vwap5"] = vwap_m[last_min]
    M["sp_bar"] = sp[last_min]                                     # spread at the signal bar's last minute
    return M


# ------------------------------------------------------------------ trade paths
def paths(M, sig5, dirs, xend_min, S, grid):
    """sig5: 5-min bar index whose close gives the signal; entry = first minute of the next 5-min bar.
    xend_min: last minute allowed (time / signal exit) per trade. S: stop distance per trade (price).
    grid: list of (stop_mult, target_mult or None). Returns dict grid_key -> R array (nan where no entry)."""
    o, h, l, c, sp = M["o"], M["h"], M["l"], M["c"], M["sp"]
    nmin = len(o)
    st5 = M["start5"]
    out = {g: np.full(len(sig5), np.nan) for g in grid}
    ent_idx = np.full(len(sig5), -1)
    for n, (i, d, xe, s) in enumerate(zip(sig5, dirs, xend_min, S)):
        if i + 1 >= len(st5) or not np.isfinite(s) or s <= 0:
            continue
        e = st5[i + 1]
        x = min(int(xe), int(M["flat_idx"][e]), nmin - 1)
        if x < e:
            continue
        if d > 0:
            px = o[e] + sp[e]
            adv = np.maximum.accumulate(px - l[e:x + 1])
            fav = np.maximum.accumulate(h[e:x + 1] - px)
            last = c[x] - px
        else:
            px = o[e]
            adv = np.maximum.accumulate(h[e:x + 1] + sp[e:x + 1] - px)
            fav = np.maximum.accumulate(px - l[e:x + 1] - sp[e:x + 1])
            last = px - (c[x] + sp[x])
        ent_idx[n] = e
        for g in grid:
            km, tm = g
            stop = km * s
            js = np.searchsorted(adv, stop, side="left")
            jt = np.searchsorted(fav, tm * stop, side="left") if tm else 10 ** 9
            if js < len(adv) and js <= jt:
                r = -1.0
            elif tm and jt < len(fav):
                r = tm
            else:
                r = last / stop
            out[g][n] = r
    return out, ent_idx


# ------------------------------------------------------------------ signals per family
def first_true_per_day(mask, day):
    m = mask.copy()
    seen = set()
    for i in np.flatnonzero(mask):
        if day[i] in seen:
            m[i] = False
        else:
            seen.add(day[i])
    return m


def rsi(x, n):
    dlt = np.diff(x, prepend=x[0])
    up = pd.Series(np.clip(dlt, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.clip(-dlt, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).fillna(50).to_numpy()


def next_true_after(mask, idx, limit):
    """For each signal index, the first index > it where mask is True (capped at idx+limit)."""
    pos = np.flatnonzero(mask)
    k = np.searchsorted(pos, idx, side="right")
    nxt = np.where(k < len(pos), pos[np.clip(k, 0, len(pos) - 1)], 10 ** 9)
    return np.minimum(nxt, idx + limit)


def families(M, rr_grid=None, ex_grid=None, bb_grid=None):
    """Yields (family, params, sig5 idx, dirs, stop unit S, xend minute, grid)."""
    sym = M["sym"]
    t5, c5, o5, h5, l5, a5 = M["t5"], M["c5"], M["o5"], M["h5"], M["l5"], M["atr5"]
    mins5, day5, st5 = M["mins5"], M["day5"], M["start5"]
    n5 = len(c5)
    lastm = len(M["t"]) - 1
    m_of = lambda i5, add_min: np.minimum(st5[np.clip(i5, 0, n5 - 1)] + add_min, lastm)
    rr_grid = rr_grid or [(1.0, 1.0), (1.0, 1.5), (1.0, 2.0), (2.0, 1.0), (2.0, 1.5), (2.0, 2.0)]
    ex_grid = ex_grid or [(1.5, None), (2.5, None)]
    bb_grid = bb_grid or [(1.0, 1.0), (1.0, 1.5)]
    tfm = M.get("tf", 5)
    opens = {"asia": 19 * 60, "london": 3 * 60, "ny": (9 * 60 + 30) if sym in INDEX else 8 * 60}
    # 1-2 opening range
    for sess, t0 in opens.items():
        for rng in (15, 30, 60):
            in_rng = (mins5 >= t0) & (mins5 < t0 + rng)
            sess_day = np.where(mins5 >= t0, day5, day5)          # same NY date (19:00 session belongs to that date)
            dfr = pd.DataFrame({"d": sess_day[in_rng], "h": h5[in_rng], "l": l5[in_rng]}).groupby("d").agg(h=("h", "max"), l=("l", "min"))
            rh = dfr.h.reindex(sess_day).to_numpy()
            rl = dfr.l.reindex(sess_day).to_numpy()
            win = (mins5 >= t0 + rng) & (mins5 < t0 + rng + 240) & np.isfinite(rh)
            up, dn = win & (c5 > rh), win & (c5 < rl)
            brk = first_true_per_day(up | dn, day5)
            idx = np.flatnonzero(brk)
            d = np.where(c5[idx] > rh[idx], 1, -1)
            yield ("orb_break", f"{sess} {rng}m", idx, d, a5[idx], m_of(idx + 1, 240), rr_grid)
            # fade: first close back inside after the break
            fi, fd = [], []
            for i, dd_ in zip(idx, d):
                j = i + 1
                while j < n5 and win[j] and day5[j] == day5[i]:
                    if (dd_ > 0 and c5[j] < rh[i]) or (dd_ < 0 and c5[j] > rl[i]):
                        fi.append(j)
                        fd.append(-dd_)
                        break
                    j += 1
            fi = np.array(fi, int)
            if len(fi):
                yield ("orb_fade", f"{sess} {rng}m", fi, np.array(fd), a5[fi], m_of(fi + 1, 240), rr_grid)
    # 3 RSI(2) extreme with 1-hour EMA side
    r2 = rsi(c5, 2)
    for th in (5, 10):
        lo_ = (r2 < th) & (np.r_[50, r2[:-1]] >= th) & (M["trend5"] > 0)
        hi_ = (r2 > 100 - th) & (np.r_[50, r2[:-1]] <= 100 - th) & (M["trend5"] < 0)
        idx = np.flatnonzero(lo_ | hi_)
        d = np.where(lo_[idx], 1, -1)
        ex_l = next_true_after(r2 > 50, idx, 12)
        ex_s = next_true_after(r2 < 50, idx, 12)
        ex = np.where(d > 0, ex_l, ex_s)
        yield ("rsi2_fade", f"th {th}", idx, d, a5[idx], m_of(ex + 1, 0), ex_grid)
    # 4 Bollinger fade
    ma = pd.Series(c5).rolling(20).mean().to_numpy()
    sd = pd.Series(c5).rolling(20).std(ddof=0).to_numpy()
    z = (c5 - ma) / sd
    zp = np.r_[0, z[:-1]]
    for th in (2.0, 2.5):
        lo_ = (z < -th) & (zp >= -th)
        hi_ = (z > th) & (zp <= th)
        idx = np.flatnonzero(lo_ | hi_)
        d = np.where(lo_[idx], 1, -1)
        ex = np.where(d > 0, next_true_after(c5 >= ma, idx, 12), next_true_after(c5 <= ma, idx, 12))
        yield ("boll_fade", f"z {th}", idx, d, a5[idx], m_of(ex + 1, 0), ex_grid)
    # 5 big bar
    ap = np.r_[np.nan, a5[:-1]]
    for mult in (2.0, 3.0):
        big = (h5 - l5) > mult * ap
        idx = np.flatnonzero(big & np.isfinite(ap))
        d = np.sign(c5[idx] - o5[idx]).astype(int)
        keep = d != 0
        idx, d = idx[keep], d[keep]
        grid = bb_grid
        yield ("bigbar_cont", f"x{mult}", idx, d, ap[idx], m_of(idx + 1, 60), grid)
        yield ("bigbar_fade", f"x{mult}", idx, -d, ap[idx], m_of(idx + 1, 60), grid)
    # 6 hour-of-day hold (entry at the hour's first minute = signal on the bar before it)
    for hr in range(24):
        idx = np.flatnonzero(mins5 == ((hr * 60 - tfm) % 1440))
        for side in (1, -1):
            yield ("hour_hold", f"{hr:02d}h {'long' if side > 0 else 'short'}", idx, np.full(len(idx), side),
                   2 * a5[idx], m_of(idx + 1, 59), [(1.5, None)])
    # 7 previous-day high / low
    pdh, pdl = M["pdh5"], M["pdl5"]
    okp = np.isfinite(pdh)
    bo_up = okp & (c5 > pdh) & (np.r_[np.inf, c5[:-1]] <= np.r_[np.inf, pdh[:-1]])
    bo_dn = okp & (c5 < pdl) & (np.r_[-np.inf, c5[:-1]] >= np.r_[-np.inf, pdl[:-1]])
    idx = np.flatnonzero(first_true_per_day(bo_up | bo_dn, day5))
    d = np.where(c5[idx] > pdh[idx], 1, -1)
    yield ("pd_break", "-", idx, d, a5[idx], m_of(idx + 1, 240), rr_grid)
    sw_s = okp & (h5 > pdh) & (c5 < pdh)
    sw_l = okp & (l5 < pdl) & (c5 > pdl)
    idx = np.flatnonzero(first_true_per_day(sw_s | sw_l, day5))
    d = np.where(sw_l[idx], 1, -1)
    yield ("pd_sweep_fade", "-", idx, d, a5[idx], m_of(idx + 1, 240), rr_grid)
    # 8 VWAP stretch fade (target = back to VWAP: expressed as a multiple of the stop)
    vw = M["vwap5"]
    for m in (2.0, 3.0):
        hi_ = c5 > vw + m * a5
        lo_ = c5 < vw - m * a5
        st = (hi_ & ~np.r_[False, hi_[:-1]]) | (lo_ & ~np.r_[False, lo_[:-1]])
        idx = np.flatnonzero(st & np.isfinite(a5))
        d = np.where(lo_[idx], 1, -1)
        S = 1.5 * a5[idx]
        tm = np.abs(c5[idx] - vw[idx]) / S
        # one target per trade: emulate by passing each trade's own target multiple
        yield ("vwap_fade", f"x{m}", idx, d, S, m_of(idx + 1, 120), [("own", tm)])
    # 9 Donchian breakout with the 1-hour side
    for n in (20, 48):
        hh = pd.Series(h5).rolling(n).max().shift(1).to_numpy()
        ll = pd.Series(l5).rolling(n).min().shift(1).to_numpy()
        up = (c5 > hh) & (M["trend5"] > 0)
        dn = (c5 < ll) & (M["trend5"] < 0)
        st = (up & ~np.r_[False, up[:-1]]) | (dn & ~np.r_[False, dn[:-1]])
        idx = np.flatnonzero(st)
        d = np.where(up[idx], 1, -1)
        yield ("donchian", f"n {n}", idx, d, 1.5 * a5[idx], m_of(idx + 1, 240), [(1.0, 2.0)])
    # 10 first-hour momentum (indices, gold)
    if sym in INDEX or sym == "GOLD":
        i0 = np.flatnonzero(mins5 == 9 * 60 + 30)
        i1 = np.flatnonzero(mins5 == 10 * 60 + 30 - tfm)
        s0 = pd.Series(o5[i0], index=day5[i0])
        s1 = pd.Series(c5[i1], index=day5[i1])
        j = pd.Series(i1, index=day5[i1])
        common = s0.index.intersection(s1.index)
        idx = j.loc[common].to_numpy()
        d = np.sign((s1.loc[common] - s0.loc[common]).to_numpy()).astype(int)
        keep = d != 0
        idx, d = idx[keep], d[keep]
        end = M["start5"][np.clip(idx + 1, 0, n5 - 1)] + (15 * 60 + 55 - (10 * 60 + 30))
        yield ("first_hour", "-", idx, d, M["atr1_5"][idx], np.minimum(end, lastm), [(1.0, None), (2.0, None)])


# ------------------------------------------------------------------ stats
def stats(R, dates):
    ok = np.isfinite(R)
    R, dates = R[ok], dates[ok]
    if len(R) < 20:
        return {"n": int(len(R))}
    s = pd.Series(R, index=pd.DatetimeIndex(dates))
    day = s.groupby(s.index.normalize()).sum()
    td = day.mean() / (day.std(ddof=1) / np.sqrt(len(day))) if day.std(ddof=1) > 0 else 0.0
    yr = s.groupby(s.index.year).mean()
    mo = s.groupby(s.index.to_period("M")).sum()
    return {"n": int(len(R)), "avg": float(R.mean()), "td": float(td), "win": float((R > 0).mean()),
            "yrs_pos": int((yr > 0).sum()), "yrs": int(len(yr)), "mo_pos": float((mo > 0).mean()),
            "per_day": float(len(R) / max(1, len(day)))}


def run_market(sym: str, periods=("build", "check")) -> pd.DataFrame:
    M = load(sym)
    rows = []
    for fam, par, idx, dirs, S, xend, grid in families(M):
        if len(idx) == 0:
            continue
        own = grid and grid[0][0] == "own"
        if own:
            tms = grid[0][1]
            Rd = {("own",): np.full(len(idx), np.nan)}
            for k_, (i, d, xe, s, tm) in enumerate(zip(idx, dirs, xend, S, tms)):
                r, _ = paths(M, [i], [d], [xe], [s], [(1.0, float(tm))])
                Rd[("own",)][k_] = list(r.values())[0][0]
            ent = np.array([M["start5"][min(i + 1, len(M["start5"]) - 1)] for i in idx])
        else:
            Rd, ent = paths(M, idx, dirs, xend, S, grid)
        dates = np.where(ent >= 0, M["t"][np.clip(ent, 0, None)], np.datetime64("NaT"))
        for g, R in Rd.items():
            for side in ("both", "long", "short"):
                m = np.ones(len(R), bool) if side == "both" else (dirs > 0 if side == "long" else dirs < 0)
                if fam == "hour_hold" and side != "both":
                    continue
                row = {"market": sym, "family": fam, "params": par, "grid": str(g), "side": side}
                for p in periods:
                    a, b = PERIODS[p]
                    pm = m & (dates >= np.datetime64(a)) & (dates < np.datetime64(b))
                    for k, v in stats(R[pm], dates[pm]).items():
                        row[f"{p}_{k}"] = v
                rows.append(row)
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        syms = sys.argv[2:] or UNIVERSE
        for s in syms:
            if not (ROOT / f"data/m1/{s.lower()}_m1.csv").exists():
                print(f"{s}: no data", flush=True)
                continue
            df = run_market(s)
            df.to_csv(OUT / f"configs_{s.lower()}.csv", index=False)
            g1 = df[(df.build_n >= 250) & (df.build_avg >= 0.05) & (df.build_td >= 3) & (df.build_yrs_pos >= 4)]
            g2 = g1[(g1.check_avg >= 0.03) & (g1.check_td >= 1.5)]
            print(f"{s}: {len(df)} configs, G1 {len(g1)}, G1+G2 {len(g2)}", flush=True)
    elif cmd == "exam":
        fin = pd.read_csv(OUT / "finalists.csv")
        rows = []
        for s in fin.market.unique():
            df = run_market(s, periods=("build", "check", "exam"))
            key = ["market", "family", "params", "grid", "side"]
            rows.append(df.merge(fin[fin.market == s][key], on=key))
        pd.concat(rows).to_csv(OUT / "exam.csv", index=False)
        print(pd.concat(rows)[key + ["exam_n", "exam_avg", "exam_td", "exam_mo_pos"]].to_string())


if __name__ == "__main__":
    main()
