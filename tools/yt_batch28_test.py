"""YouTube hunt batch 28 (2026-11-27): re-tests after the full-model transcript check.
Plan: results/yt_hunt/batch28_PLAN.md (written before testing).

  python tools/yt_batch28_test.py [parts, e.g. 1 2 5]   -> results/yt_hunt/batch28_results.txt + .json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch6_test as B6         # noqa: E402
import tools.yt_batch18_test as T18       # noqa: E402
import tools.yt_batch19_test as T19       # noqa: E402
import tools.yt_batch20_test as T20       # noqa: E402
import tools.yt_batch21_test as T21       # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


# ------------------------------------------------------------------ 1 opening-range fade, M15 trend, optional Heikin Ashi
def heikin(o, h, l, c):
    hc = (o + h + l + c) / 4
    ho = np.empty_like(hc)
    ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(hc)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return ho, np.maximum(h, np.maximum(ho, hc)), np.minimum(l, np.minimum(ho, hc)), hc


def m15_trend(B):
    B15 = R23.load(B["m"], "m15")
    c15 = B15["c"]
    e = {k: L.ema(c15, k) for k in (20, 50, 100, 200)}
    up = (e[20] > e[50]) & (e[50] > e[100]) & (e[100] > e[200])
    dn = (e[20] < e[50]) & (e[50] < e[100]) & (e[100] < e[200])
    end15 = pd.DatetimeIndex(B15["t"]) + pd.Timedelta(minutes=15)
    x = pd.DataFrame({"end": end15, "up": up, "dn": dn}).sort_values("end")
    tgt = pd.DataFrame({"end": pd.DatetimeIndex(B["t"]) + pd.Timedelta(minutes=B["tf"])})
    m = pd.merge_asof(tgt, x, on="end", direction="backward")
    return m.up.fillna(False).to_numpy(bool), m.dn.fillna(False).to_numpy(bool)


def orb_fade2(B, ha=False):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    tfm = B["tf"]
    upt, dnt = m15_trend(B)
    if ha:
        _, sh, sl, sc = heikin(o, h, l, c)
    else:
        sh, sl, sc = h, l, c
    gL, gS = T18.wvf(sc, sl, sh), T18.wvf(sc, sl, sh, inverse=True)
    rows = []
    for _, ix in pd.Series(np.arange(n), index=t.normalize()).groupby(level=0):
        ix = ix.to_numpy()
        mm = mins[ix]
        box = ix[(mm >= 570) & (mm < 585)]
        if len(box) != max(15 // tfm, 1) or not (mm >= 950).any():
            continue
        rh, rl = h[box].max(), l[box].min()
        rng = rh - rl
        end = ix[mm + tfm <= 955].max()
        scan = ix[(mm >= 585) & (mm < 720)]
        poked_lo = poked_hi = False
        pinkL = pinkS = None
        for i in scan:
            if l[i] <= rl + 0.1 * rng:
                poked_lo = True
            if h[i] >= rh - 0.1 * rng:
                poked_hi = True
            if i > 0 and gL[i - 1] and not gL[i]:
                pinkL = i
            if i > 0 and gS[i - 1] and not gS[i]:
                pinkS = i
            d = 0
            if upt[i] and poked_lo and pinkL is not None and i > pinkL and i - pinkL <= 6 and sc[i] > sh[pinkL]:
                d, stop, tgt = 1, l[box[0]:i + 1].min(), rh
            elif dnt[i] and poked_hi and pinkS is not None and i > pinkS and i - pinkS <= 6 and sc[i] < sl[pinkS]:
                d, stop, tgt = -1, h[box[0]:i + 1].max() + sp[i], rl
            if not d:
                continue
            fi = i + 1
            if fi > end:
                break
            fp = o[fi] + (sp[fi] if d > 0 else 0.0)
            if (fp - stop) * d <= 0 or (tgt - fp) * d <= 0:
                break
            R, ex = L.walk_custom(B, fi, d, fp, stop, None, [(tgt, 1.0)], False, end)
            if np.isfinite(R):
                rows.append({"ny": t[fi], "dir": d, "R": R, "market": B["m"], "tf": f"M{tfm}", "coin": L.coin_matched(B, fi, ex, abs(fp - stop))})
            break
    return rows


def part1():
    say("== 1 Failed opening-range fade + VIX Fix, trend EMAs from the 15-minute chart (Chad Trades, VNQbHIa5KE8)")
    for ha, lab in ((False, "normal candles"), (True, "Heikin Ashi candles")):
        rows = []
        for m in ("US100Cash", "US500Cash"):
            rows += orb_fade2(R23.load(m, "m5"), ha)
        B1.summarize(f"VNQbHIa5KE8_{'ha' if ha else 'plain'}", rows, f"US100 + US500 M5, M15 trend, {lab}")


# ------------------------------------------------------------------ 2 yen SMA60 turn with the video's fixed $ stop / target
def yen_sigs(B, stop_d=0.00032, tgt_d=0.00016):
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    px, hh = 1.0 / c, 1.0 / l
    s = L.sma(px, 60)
    slope = (s - np.r_[np.full(2, np.nan), s[:-2]]) / 2
    up_close = px > np.r_[np.nan, hh[:-1]]
    sigs = []
    for i in range(63, n - 1):
        if slope[i - 1] <= 0 < slope[i] and px[i] > s[i]:
            sigs.append((i, -1, (lambda fp: 1.0 / (1.0 / fp - stop_d)), (lambda fp: [(1.0 / (1.0 / fp + tgt_d), 1.0)]), n - 1, None, up_close))
    return sigs


def part2():
    say("== 2 Yen SMA60 turn, stop $2,000 / target $1,000 on the e-mini yen = 0.00032 / 0.00016 USD per yen (SoloQuantTrader, laNeMMUs5Uo)")
    B = R23.load("USDJPY", "d1")
    rows = T19.run_list(B, yen_sigs(B), "D1")
    B1.summarize("laNeMMUs5Uo_yen_fixed", rows, "yen (short USDJPY) D1, fixed yen-price stop/target")
    rows = []
    for m in MK:
        Bm = R23.load(m, "d1")
        rows += T19.run_list(Bm, T19.sma_turn(Bm, stop_pct=0.036, tgt_pct=0.018), "D1")
    B1.summarize("laNeMMUs5Uo_11_wide", rows, "11 markets D1, 3.6% stop / 1.8% target (the yen's at USDJPY 113)")


# ------------------------------------------------------------------ 3 ZigZag channel turning inside out
def inside_out_dir(c, step, k=8):
    n = len(c)
    peaks, troughs = T20.zigzag(c, step)
    ev = sorted([(conf, "p") for _, _, conf in peaks] + [(conf, "t") for _, _, conf in troughs])
    P, T = [], []
    pi = ti = 0
    gap = np.full(n, np.nan)
    avg = np.full(n, np.nan)
    for j, (conf, kind) in enumerate(ev):
        if kind == "p":
            P.append(peaks[pi]); pi += 1
        else:
            T.append(troughs[ti]); ti += 1
        if len(P) < k or len(T) < k:
            continue
        bp, ap = np.polyfit([x[0] for x in P[-k:]], [x[1] for x in P[-k:]], 1)
        bt, at = np.polyfit([x[0] for x in T[-k:]], [x[1] for x in T[-k:]], 1)
        nxt = ev[j + 1][0] if j + 1 < len(ev) else n
        idx = np.arange(conf, min(nxt, n))
        gap[idx] = (ap + bp * idx) - (at + bt * idx)
        avg[idx] = (bp + bt) / 2
    out = np.zeros(n)
    cur = 0
    for i in range(1, n):
        if np.isfinite(gap[i]) and np.isfinite(gap[i - 1]) and np.sign(gap[i]) != np.sign(gap[i - 1]) and gap[i] != 0:
            cur = 1 if avg[i] > 0 else -1
        out[i] = cur
    return out


def zz2_rows(B, step, use_filter=True, look=72):
    c, a, n = B["c"], B["atr"], B["n"]
    dirn = inside_out_dir(c, step)
    sig = []
    for i in range(look + 1, n - 1):
        if dirn[i] != 0 and dirn[i] != dirn[i - 1] and np.isfinite(a[i]):
            d = int(dirn[i])
            if use_filter and (c[i] - c[i - look]) * d > 0.5 * step * c[i]:
                continue
            sig.append((i, d, (lambda fp, x=a[i], dd=d: fp - dd * B6.NOSTOP * 2 * x), [], {}))
    flip_dn = np.r_[False, (dirn[1:] == -1) & (dirn[:-1] != -1)]
    flip_up = np.r_[False, (dirn[1:] == 1) & (dirn[:-1] != 1)]
    rows = B6.run_market_sar(B, sig, lambda d: flip_dn if d > 0 else flip_up)
    for r in rows:
        r["R"] *= B6.NOSTOP
        r["coin"] *= B6.NOSTOP
        r["market"] = B["m"]
        r["tf"] = "H1"
    return rows


def part3():
    say("== 3 ZigZag channel turning inside out (peak line crosses the trough line), 72-hour chase filter (nOnMtJr87WY); R = 2 ATR")
    for mult, lab in ((1.0, "step 1% FX / 2% gold+indices / 5% BTC"), (0.5, "half step")):
        rows_fx, rows_all = [], []
        for m in MK:
            r = zz2_rows(R23.load(m, "h1"), T20.step_for(m, mult))
            rows_all += r
            if m in T20.FX:
                rows_fx += r
        B1.summarize(f"nOnMtJr87WY_io_fx_{mult}", rows_fx, f"7 FX majors H1, filter, {lab}")
        B1.summarize(f"nOnMtJr87WY_io_all_{mult}", rows_all, f"11 markets H1, filter, {lab}")


# ------------------------------------------------------------------ 4 Minervini volatility contraction pattern
def pullbacks(x, step=0.05):
    """5% zigzag on closes x, x[0] = first peak. Returns [(depth fraction, trough index)] for each pullback."""
    out, peak, trough, ti, d = [], x[0], x[0], 0, -1
    for i in range(1, len(x)):
        v = x[i]
        if d < 0:
            if v < trough:
                trough, ti = v, i
            elif v >= trough * (1 + step):
                out.append(((peak - trough) / peak, ti))
                d, peak = 1, v
        else:
            if v > peak:
                peak = v
            elif v <= peak * (1 - step):
                d, trough, ti = -1, v, i
    if d < 0 and (peak - trough) / peak >= step:
        out.append(((peak - trough) / peak, ti))
    return out


def vcp(cost=0.001, start="1996-01-01", added_only=False, tgt_R=None, n_rand=5, seed=11):
    P = pd.read_pickle(ROOT / "data/sp500/prices.pkl", compression="gzip")
    V = pd.read_pickle(ROOT / "data/sp500/volume.pkl", compression="gzip")
    O, H, Lo, C = (P[k].astype(float) for k in ("Open", "High", "Low", "Close"))
    V = V.reindex(index=C.index, columns=C.columns)
    s50, s150, s200 = C.rolling(50).mean(), C.rolling(150).mean(), C.rolling(200).mean()
    lo52, hi52 = Lo.rolling(252).min(), H.rolling(252).max()
    rank = (C / C.shift(252) - 1).rank(axis=1, pct=True)
    tmpl = (C > s50) & (s50 > s150) & (s150 > s200) & (s200 > s200.shift(20)) & (C >= 1.3 * lo52) & (C >= 0.75 * hi52) & (rank >= 0.7)
    hi60 = H.rolling(60).max().shift(1)
    vavg = V.rolling(50).mean().shift(1)
    cand = tmpl & (C > hi60) & (V > 1.5 * vavg)
    if added_only:
        mem = pd.read_csv(ROOT / "data/sp500_members.csv")
        mem["Symbol"] = mem.Symbol.str.replace(".", "-", regex=False)
        add = pd.to_datetime(mem.set_index("Symbol")["Date added"], errors="coerce").reindex(C.columns)
        cand &= pd.DataFrame(C.index.to_numpy()[:, None] >= add.to_numpy()[None, :], index=C.index, columns=C.columns)
    Hv, Lv, Cv, Ov, S50 = H.to_numpy(), Lo.to_numpy(), C.to_numpy(), O.to_numpy(), s50.to_numpy()
    idx = C.index
    k0 = idx.searchsorted(pd.Timestamp(start))
    sigs = []
    for i, j in zip(*np.where(cand.to_numpy())):
        if i < max(k0, 61):
            continue
        win = Hv[i - 60:i, j]
        if not np.isfinite(win).all():
            continue
        p = i - 60 + int(np.argmax(win))
        if i - p < 15:
            continue
        pb = pullbacks(Cv[p:i, j])
        dep = [x[0] for x in pb]
        if len(dep) < 2 or any(dep[q + 1] >= dep[q] for q in range(len(dep) - 1)) or dep[-1] >= 0.10:
            continue
        tr = p + pb[-1][1]
        stop_lo = np.nanmin(Lv[max(tr - 1, p):min(tr + 2, i), j])
        sigs.append((i, j, stop_lo))

    def walk(i, j, stop_lo=None, stop_pct=None):
        e = i + 1
        if e >= len(idx) or not np.isfinite(Ov[e, j]):
            return None
        ep = Ov[e, j]
        stop = max(stop_lo, ep * 0.92) if stop_pct is None else ep * (1 - stop_pct)
        if not np.isfinite(stop) or stop >= ep:
            return None
        risk = ep - stop
        tgt = ep + tgt_R * risk if tgt_R else np.inf
        px, k = None, e
        for k in range(e, len(idx)):
            lo, hi, op, cl = Lv[k, j], Hv[k, j], Ov[k, j], Cv[k, j]
            if not np.isfinite(lo):
                px = Cv[k - 1, j]
                break
            if lo <= stop:
                px = min(stop, op) if k > e else stop
                break
            if k > e and hi >= tgt:
                px = max(tgt, op)
                break
            if tgt_R is None and np.isfinite(S50[k, j]) and cl < S50[k, j]:
                px = Ov[k + 1, j] if k + 1 < len(idx) and np.isfinite(Ov[k + 1, j]) else cl
                k += 1
                break
        if px is None:
            px = Cv[-1, j]
        pnl = px * (1 - cost) - ep * (1 + cost)
        return pnl / risk, pnl / ep, k, (ep - stop) / ep

    rng = np.random.default_rng(seed)
    rows, busy = [], {}
    for i, j, stop_lo in sorted(sigs):
        if busy.get(j, -1) >= i:
            continue
        r = walk(i, j, stop_lo)
        if r is None:
            continue
        R, pct, ex, spct = r
        busy[j] = ex
        live = np.where(np.isfinite(Ov[i + 1]) & np.isfinite(Cv[max(i - 260, 0)]))[0]
        rr = [walk(i, int(q), stop_pct=spct) for q in rng.choice(live, n_rand)]
        rr = [x[0] for x in rr if x is not None]
        rows.append({"ny": idx[i + 1], "R": R, "pct": pct, "coin": np.mean(rr) if rr else np.nan, "days": ex - i - 1})
    return pd.DataFrame(rows)


def part4():
    say("== 4 Minervini trend template + volatility contraction pattern, breakout on 1.5x volume (WJS0YjrdJac)")
    for added in (False, True):
        for tgt, lab in ((2.0, "2R target"), (3.0, "3R target"), (None, "close under the 50-day average")):
            df = vcp(added_only=added, tgt_R=tgt)
            key = f"WJS0YjrdJac_vcp_{'added' if added else 'all'}_{tgt or 'ma'}"
            if df.empty:
                say(f"   {lab}: no trades")
                continue
            T21.stock_line(key, f"{'joined-index only' if added else 'all members'}, {lab}, 1996-2026", df)


# ------------------------------------------------------------------ 5 15-minute candle fade, stop half the target
def candle_fade2(B, stop_mult=0.5):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    d1 = R23.load(B["m"], "d1")
    da = pd.Series(d1["atr"], index=pd.DatetimeIndex(d1["t"]).normalize() + pd.Timedelta(days=1))
    da = da[~da.index.duplicated()]
    rows = []
    for dte, ix in pd.Series(np.arange(n), index=t.normalize()).groupby(level=0):
        ix = ix.to_numpy()
        mm = mins[ix]
        first = ix[mm == 570]
        ends = ix[mm + 15 <= 955]
        if not len(first) or not len(ends):
            continue
        j = int(first[0])
        atr_d = da.asof(dte) if len(da) else np.nan
        rng = h[j] - l[j]
        if not np.isfinite(atr_d) or rng <= 0.25 * atr_d or c[j] == o[j]:
            continue
        d = 1 if c[j] < o[j] else -1
        lim = l[j] if d > 0 else h[j]
        tgt_dist = 0.382 * rng
        end = int(ends.max())
        for k in ix[(mm >= 585) & (mm < 660)]:
            k = int(k)
            if not ((l[k] <= lim) if d > 0 else (h[k] + sp[k] >= lim)):
                continue
            fp = min(lim, o[k] + sp[k]) if d > 0 else max(lim, o[k])
            stop = fp - d * stop_mult * tgt_dist
            R, ex = L.walk_custom(B, k, d, fp, stop, None, [(fp + d * tgt_dist, 1.0)], False, end)
            if np.isfinite(R):
                rows.append({"ny": t[k], "dir": d, "R": R, "market": B["m"], "tf": "M15", "coin": L.coin_matched(B, k, ex, abs(fp - stop))})
            break
    return rows


def part5():
    say("== 5 15-minute opening candle fade, 38.2% target, stop HALF the target distance (1:2 risk:reward) (qDtlJZE3Bvo)")
    rows = []
    for m in ("US100Cash", "US500Cash"):
        rows += candle_fade2(R23.load(m, "m15"))
    B1.summarize("qDtlJZE3Bvo_fixed", rows, "US100 + US500 M15 2022-26")


# ------------------------------------------------------------------ 6 The Strat, four-index inside bar on :30 hourly bars
def hourly30(t, o, h, l, c):
    key = (pd.DatetimeIndex(t) - pd.Timedelta(minutes=30)).floor("h") + pd.Timedelta(minutes=30)
    x = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}, index=key)
    return x.groupby(level=0).agg({"o": "first", "h": "max", "l": "min", "c": "last"})


def raw15(m):
    d = pd.read_csv(ROOT / f"data/{m.lower()}_m15.csv", parse_dates=["time"])
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"]).sort_values("ny")
    return d.ny.to_numpy(), *(d[k].to_numpy(float) for k in ("open", "high", "low", "close"))


def strat4():
    idxs = ("US500Cash", "US100Cash", "US30Cash", "US2000Cash")
    HB = {m: hourly30(*raw15(m)) for m in idxs}
    common = HB[idxs[0]].index
    for m in idxs[1:]:
        common = common.intersection(HB[m].index)
    sess = common[((common.hour * 60 + common.minute) >= 570) & ((common.hour * 60 + common.minute) <= 870)]   # 09:30 .. 14:30 starts
    inside = pd.Series(True, index=sess)
    for m in idxs:
        x = HB[m]
        prev = x.shift(1)
        ok = (x.h < prev.h) & (x.l > prev.l)
        inside &= ok.reindex(sess).fillna(False)
        # previous bar must be the hour right before (same session)
        inside &= pd.Series((x.index.to_series().diff() == pd.Timedelta(hours=1)).reindex(sess).fillna(False).to_numpy(), index=sess)
    sig_hours = inside[inside].index
    rows = []
    for m in ("US500Cash", "US100Cash"):
        B = R23.load(m, "m15")
        t = pd.DatetimeIndex(B["t"])
        o, h, l, sp, n = B["o"], B["h"], B["l"], B["sp"], B["n"]
        x = HB[m]
        s = x[((x.index.hour * 60 + x.index.minute) >= 570) & ((x.index.hour * 60 + x.index.minute) <= 930)]
        d_open = s.o.groupby(s.index.normalize()).transform("first")
        w_open = s.o.groupby(s.index.to_period("W")).transform("first")
        mo_open = s.o.groupby(s.index.to_period("M")).transform("first")
        hkey = (t - pd.Timedelta(minutes=30)).floor("h") + pd.Timedelta(minutes=30)
        hopen = x.o.reindex(hkey).to_numpy()
        pos = pd.Series(np.arange(n), index=t)
        for hs in sig_hours:
            if hs not in s.index:
                continue
            bar, prev = x.loc[hs], x.loc[hs - pd.Timedelta(hours=1)]
            cu = bar.c > bar.o and bar.c > d_open[hs] and bar.c > w_open[hs] and bar.c > mo_open[hs]
            cd = bar.c < bar.o and bar.c < d_open[hs] and bar.c < w_open[hs] and bar.c < mo_open[hs]
            if not (cu or cd):
                continue
            nxt = pos[(pos.index >= hs + pd.Timedelta(hours=1)) & (pos.index < hs + pd.Timedelta(hours=2))]
            day_end = pos[(pos.index.normalize() == hs.normalize()) & ((pos.index.hour * 60 + pos.index.minute) <= 930)]
            if not len(nxt) or not len(day_end):
                continue
            end = int(day_end.iloc[-1])
            for k in nxt.to_numpy():
                k = int(k)
                if k > end:
                    break
                if cu and h[k] + sp[k] >= bar.h:
                    d, fp, stop, tgt = 1, max(bar.h, o[k] + sp[k]), bar.l, prev.h
                elif cd and l[k] <= bar.l:
                    d, fp, stop, tgt = -1, min(bar.l, o[k]), bar.h + sp[k], prev.l
                else:
                    continue
                if (tgt - fp) * d <= 0 or (fp - stop) * d <= 0:
                    break
                trail = hopen if d > 0 else hopen + sp
                R, ex = L.walk_custom(B, k, d, fp, stop, None, [(tgt, 1.0)], False, end, trail)
                if np.isfinite(R):
                    rows.append({"ny": t[k], "dir": d, "R": R, "market": m, "tf": "M15", "coin": L.coin_matched(B, k, ex, abs(fp - stop))})
                break
    return rows, len(sig_hours)


def part6():
    say("== 6 The Strat: SPY/QQQ/DIA/IWM proxies all inside on the same :30 hour, continuity, magnitude target, trail to the hour open (RNP18fVDZ54)")
    rows, k = strat4()
    say(f"   four-index inside hours in the session: {k}")
    B1.summarize("RNP18fVDZ54_4idx", rows, "US500 + US100 traded, M15 2022-26")


def main():
    parts = sys.argv[1:] or ["1", "2", "3", "4", "5", "6"]
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 28 - re-tests after the full-model transcript check (plan: results/yt_hunt/batch28_PLAN.md)\n")
    for p in parts:
        globals()[f"part{p}"]()
        say("")
    suf = "" if len(parts) == 6 else "_" + "".join(parts)
    (OUT / f"batch28_results{suf}.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / f"batch28_results{suf}.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
