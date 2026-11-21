"""Strategies from the user's video batch (2026-11-13), coded from the transcripts
in videos/*.txt and PRE-REGISTERED before any result was seen. Shared engine:
1-min bid/ask bars (exact from real XM ticks for 7 markets, MT5 M1 + spread x1.3
for 4 FX pairs), NY clock, stop-first on ambiguous bars, flat 16:00 NY, one trade
per market per day, coin-flip null (same entries, random side, same R geometry).

SB_LDN  "The ICT Silver Bullet Strategy They Don't Want You To See" (Trading Geek)
        London session high/low (03:00-08:00 NY). Between 08:00 and 11:00 NY price
        sweeps one of them -> wait for a market-structure shift: a 1-min close
        beyond the latest confirmed 1-min swing in the new direction on a
        displacement candle (body >= 1.5x the 20-bar average body). The fair
        value gap created in that displacement leg -> limit entry at its near
        edge, stop beyond its far edge ("below the FVG"; variant: beyond FVG
        candle 1, the common ICT placement), target = the nearest confirmed opposite
        swing (high for longs) beyond the entry. Unfilled by 11:00 = no trade.
SB_9AM  same video, indices version: the 09:00-10:00 NY hourly candle's high/low;
        a sweep between 10:00 and 11:00 -> same shift + FVG entry, same stop and
        target.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.tjr_test import (BAR_MARKETS, TICK_MARKETS, m1_from_csv,  # noqa: E402
                            m1_from_ticks, swings, to_ny)

OUT = Path("results/video_batch")
REC = None   # set to a list to record entries (ny time, dir, entry price) for tools/video_usual_test.py


# ------------------------------------------------------------ shared pieces
def day_arrays(g: pd.DataFrame):
    return {k: g[k].to_numpy() for k in ("open", "high", "low", "close", "aopen", "ahigh", "alow", "aclose", "mins")}


def shift_and_fvg(a, start, direction, end_min, disp=1.5):
    """From bar `start` (just after a sweep), find the market-structure shift
    in `direction` on a displacement candle, then the FVG formed in that leg.
    Returns (fvg_near, fvg_far, shift_bar) or None."""
    o, h, l, c, mins = a["open"], a["high"], a["low"], a["close"], a["mins"]
    sh, sl = swings(h, l)
    body = np.abs(c - o)
    avgb = pd.Series(body).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    for i in range(start + 1, len(c)):
        if mins[i] >= end_min:
            return None
        lvl = sh[i - 1] if direction > 0 else sl[i - 1]
        if not np.isfinite(lvl) or not np.isfinite(avgb[i]):
            continue
        brk = (c[i] > lvl) if direction > 0 else (c[i] < lvl)
        if brk and body[i] >= disp * avgb[i]:
            # the FVG of the displacement leg: search bars start..i+2
            for j in range(min(i + 2, len(c) - 1), start + 1, -1):
                if direction > 0 and l[j] > h[j - 2]:
                    return (l[j], h[j - 2], j, l[j - 2])
                if direction < 0 and h[j] < l[j - 2]:
                    return (h[j], l[j - 2], j, h[j - 2])
            return None
    return None


def fill_and_walk(a, fvg, direction, end_min, target, stop_c1=False):
    """Limit at the FVG near edge (fills when price trades back into it),
    stop beyond the far edge of the gap, fixed target price. Returns R or None."""
    near, far, jbar, c1 = fvg
    o, h, l, c = a["open"], a["high"], a["low"], a["close"]
    ao, ah, al, ac, mins = a["aopen"], a["ahigh"], a["alow"], a["aclose"], a["mins"]
    stop = c1 if stop_c1 else far
    e_i = None
    for k in range(jbar + 1, len(c)):
        if mins[k] >= end_min:
            return None
        if direction > 0:
            if h[k] >= target:
                return None                               # ran to target without us
            if al[k] <= near:
                e_i, entry = k, min(near, ao[k])
                break
        else:
            if al[k] <= target:
                return None
            if h[k] >= near:
                e_i, entry = k, max(near, o[k])
                break
    if e_i is None:
        return None
    risk = (entry - stop) if direction > 0 else (stop - entry)
    if risk <= 0 or (direction > 0 and target <= entry) or (direction < 0 and target >= entry):
        return None
    return {"e_i": e_i, "entry": entry, "risk": risk, "dir": direction, "tR": abs(target - entry) / risk}


def walk_R(a, t, flip=None):
    o, h, l, c = a["open"], a["high"], a["low"], a["close"]
    ao, ah, al, ac = a["aopen"], a["ahigh"], a["alow"], a["aclose"]
    d, e_i, risk, tR = t["dir"], t["e_i"], t["risk"], t["tR"]
    entry = t["entry"]
    if flip is not None:
        d = flip
        entry = ao[e_i] if d > 0 else o[e_i]
    stop, tgt = entry - d * risk, entry + d * tR * risk
    last = e_i
    for j in range(e_i, len(o)):
        if j > e_i and a["mins"][j] >= 16 * 60 and a["mins"][j - 1] < 16 * 60:
            break
        lo_x, hi_x = (l[j], h[j]) if d > 0 else (al[j], ah[j])
        if (d > 0 and lo_x <= stop) or (d < 0 and hi_x >= stop):
            px = min(stop, o[j]) if d > 0 else max(stop, ao[j])
            return (px - entry) * d / risk
        if (d > 0 and hi_x >= tgt) or (d < 0 and lo_x <= tgt):
            return tR
        last = j
    px = c[last] if d > 0 else ac[last]
    return (px - entry) * d / risk


def nearest_opposite_swing(a, upto, direction, entry):
    sh, sl = swings(a["high"], a["low"])
    # all confirmed swings up to `upto`: collect distinct values
    vals = sh[:upto] if direction > 0 else sl[:upto]
    vals = vals[np.isfinite(vals)]
    if direction > 0:
        c = vals[vals > entry]
        return c.min() if len(c) else None
    c = vals[vals < entry]
    return c.max() if len(c) else None


# ------------------------------------------------------------ strategies
def sb_day(g: pd.DataFrame, mode: str, stop_c1=False):
    a = day_arrays(g)
    mins, h, l = a["mins"], a["high"], a["low"]
    if mode == "SB_LDN":
        ref = (mins >= 180) & (mins < 480)
        w0, w1 = 480, 660
    else:
        ref = (mins >= 540) & (mins < 600)
        w0, w1 = 600, 660
    if ref.sum() < 30:
        return None
    hi, lo = h[ref].max(), l[ref].min()
    win = np.flatnonzero((mins >= w0) & (mins < w1))
    if not len(win):
        return None
    for i in win:
        pre_h = h[(mins >= mins[ref][-1]) & (np.arange(len(h)) < i)].max(initial=-np.inf)
        pre_l = l[(mins >= mins[ref][-1]) & (np.arange(len(h)) < i)].min(initial=np.inf)
        if h[i] > hi and pre_h <= hi:
            direction = -1
        elif l[i] < lo and pre_l >= lo:
            direction = 1
        else:
            continue
        fvg = shift_and_fvg(a, i, direction, w1)
        if fvg is None:
            return None
        tgt = nearest_opposite_swing(a, fvg[2], direction, fvg[0])
        if tgt is None:
            return None
        t = fill_and_walk(a, fvg, direction, w1, tgt, stop_c1)
        return (a, t) if t else None
    return None


STRATS = {"SB_LDN (stop beyond the gap)": lambda g: sb_day(g, "SB_LDN"),
          "SB_LDN (stop beyond FVG candle 1)": lambda g: sb_day(g, "SB_LDN", True),
          "SB_9AM (stop beyond the gap)": lambda g: sb_day(g, "SB_9AM"),
          "SB_9AM (stop beyond FVG candle 1)": lambda g: sb_day(g, "SB_9AM", True)}


def run(strats: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = {m: m1_from_ticks(m) for m in TICK_MARKETS}
    data.update({m: m1_from_csv(m) for m in BAR_MARKETS})
    lines = []
    for name, fn in strats.items():
        lines.append(f"== {name}")
        pooled = []
        for m, d in data.items():
            if d is None:
                continue
            dn = to_ny(d)
            res = []
            for _, g in dn.groupby("day"):
                g = g.reset_index(drop=True)
                out = fn(g)
                if out:
                    a, t = out
                    r = walk_R(a, t)
                    rng = np.random.default_rng(len(res) + 1)
                    coin = np.mean([walk_R(a, t, int(rng.choice([-1, 1]))) for _ in range(20)])
                    res.append((r, coin, t["tR"], (a["aopen"][t["e_i"]] - a["open"][t["e_i"]]) / t["risk"]))
            if not res:
                lines.append(f"   {m:<10} no trades")
                continue
            x = np.array(res)
            r = x[:, 0]
            pooled += list(r)
            tt = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else 0
            lines.append(f"   {m:<10} {len(r):>3} trades  win {100*(r>0).mean():3.0f}%  avg {r.mean():+.3f}R  t {tt:+.1f}  "
                         f"total {r.sum():+6.1f}R  | target {np.median(x[:,2]):.1f}R  spread {np.median(x[:,3]):.2f}R  | coin {x[:,1].mean():+.3f}R")
        p = np.array(pooled)
        if len(p) > 2:
            tt = p.mean() / (p.std(ddof=1) / np.sqrt(len(p)))
            lines.append(f"   {'ALL':<10} {len(p):>3} trades  win {100*(p>0).mean():3.0f}%  avg {p.mean():+.3f}R  t {tt:+.1f}  total {p.sum():+.1f}R")
        lines.append("")
    txt = "\n".join(lines)
    print(txt)
    with open(OUT / "summary.txt", "a", encoding="utf-8") as fh:
        fh.write(txt + "\n")


if __name__ == "__main__":
    run(STRATS)


# ====================================================================
# GOLD_SCALP  "BEST Gold Scalping Strategy Beginner to PRO" (Trading Geek)
#   trend    1-hour AND 15-min structure agree: the latest confirmed swing
#            broken by a close (bullish after a close above the last swing
#            high, bearish after a close below the last swing low).
#   zone     15-min demand zones (bullish) = each confirmed 15-min swing low
#            candle from its low to its body top, formed after the last 15-min
#            bullish break; untouched until price trades into it. Supply zones
#            mirror this for a bearish trend.
#   entry    while price is inside a zone: a 1-min swing low is swept (traded
#            below), then a 1-min candle closes back above that swing low (his
#            "additional candle" confirmation) -> enter at the next open.
#   stop     below the sweep low ("protected low").  target = the nearest
#            confirmed 15-min swing high above the entry (mirror for shorts).
#   hours    every hour except 16:00-19:00 NY (rollover); one position at a
#            time; flat at 16:00 NY.
# ====================================================================
def _tf(dn: pd.DataFrame, rule: str) -> pd.DataFrame:
    x = dn.set_index("ny")[["open", "high", "low", "close"]].resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    x["end"] = x.index + pd.Timedelta(rule)
    return x.reset_index()


def _trend_state(x: pd.DataFrame) -> np.ndarray:
    h, l, c = x.high.to_numpy(), x.low.to_numpy(), x.close.to_numpy()
    sh, sl = swings(h, l)
    st = np.zeros(len(c))
    s = 0
    for i in range(1, len(c)):
        if np.isfinite(sh[i - 1]) and c[i] > sh[i - 1]:
            s = 1
        elif np.isfinite(sl[i - 1]) and c[i] < sl[i - 1]:
            s = -1
        st[i] = s
    return st


def gold_scalp_market(d: pd.DataFrame, min_tR: float = 0.0, fixed_R: float | None = None):
    dn = to_ny(d).reset_index(drop=True)
    h1, m15 = _tf(dn, "60min"), _tf(dn, "15min")
    s1, s15 = _trend_state(h1), _trend_state(m15)
    # map trend states onto 1-min bars by bar END time (causal)
    t = dn.ny.to_numpy()
    tr1 = s1[np.clip(np.searchsorted(h1.end.to_numpy(), t, side="right") - 1, 0, None)]
    tr1[np.searchsorted(h1.end.to_numpy(), t, side="right") == 0] = 0
    i15 = np.searchsorted(m15.end.to_numpy(), t, side="right") - 1
    tr15 = np.where(i15 >= 0, s15[np.clip(i15, 0, None)], 0)
    # 15-min swings and zones (known after confirmation = 2 bars later)
    H, L, O, C = (m15[k].to_numpy() for k in ("high", "low", "open", "close"))
    zones = []   # (confirm_end_time, side, lo, hi)
    for j in range(2, len(H) - 2):
        conf = m15.end.iloc[j + 2]
        if L[j] == min(L[j - 2:j + 3]):
            zones.append((conf, 1, L[j], max(O[j], C[j])))
        if H[j] == max(H[j - 2:j + 3]):
            zones.append((conf, -1, min(O[j], C[j]), H[j]))
    zt = np.array([z[0] for z in zones], dtype="datetime64[ns]")
    sh15 = [(m15.end.iloc[j + 2], H[j]) for j in range(2, len(H) - 2) if H[j] == max(H[j - 2:j + 3])]
    sl15 = [(m15.end.iloc[j + 2], L[j]) for j in range(2, len(L) - 2) if L[j] == min(L[j - 2:j + 3])]
    a = {k: dn[k].to_numpy() for k in ("open", "high", "low", "close", "aopen", "ahigh", "alow", "aclose", "mins")}
    o, h, l, c = a["open"], a["high"], a["low"], a["close"]
    msh, msl = swings(h, l)
    mins = a["mins"]
    used = set()
    trades = []
    i = 30
    N = len(c)
    while i < N - 2:
        d_ = tr1[i] if tr1[i] == tr15[i] else 0
        if d_ == 0 or 16 * 60 <= mins[i] < 19 * 60:
            i += 1
            continue
        # active zones of the trend side, confirmed and untouched before bar i
        k = np.searchsorted(zt, t[i], side="right")
        hit = None
        for zi in range(k - 1, max(-1, k - 40), -1):
            zc, side, zlo, zhi = zones[zi]
            if side != d_ or zi in used:
                continue
            if zlo <= (l[i] if d_ > 0 else h[i]) <= zhi or (d_ > 0 and l[i] <= zhi and h[i] >= zlo) or (d_ < 0 and h[i] >= zlo and l[i] <= zhi):
                hit = zi
                break
        if hit is None:
            i += 1
            continue
        used.add(hit)
        # inside the zone: sweep of a 1-min swing, then a close back
        entry_i = None
        sweep_ext = None
        for j in range(i, min(i + 120, N - 1)):
            lvl = msl[j - 1] if d_ > 0 else msh[j - 1]
            if not np.isfinite(lvl):
                continue
            if sweep_ext is None:
                if (d_ > 0 and l[j] < lvl) or (d_ < 0 and h[j] > lvl):
                    sweep_ext, swept = (l[j] if d_ > 0 else h[j]), lvl
                continue
            sweep_ext = min(sweep_ext, l[j]) if d_ > 0 else max(sweep_ext, h[j])
            if (d_ > 0 and c[j] > swept) or (d_ < 0 and c[j] < swept):
                entry_i = j + 1
                break
        if entry_i is None or 16 * 60 <= mins[entry_i] < 19 * 60:
            i += 1
            continue
        entry = a["aopen"][entry_i] if d_ > 0 else o[entry_i]
        risk = (entry - sweep_ext) if d_ > 0 else (sweep_ext - entry)
        te = t[entry_i]
        cands = [v for (ct, v) in (sh15 if d_ > 0 else sl15) if np.datetime64(ct) <= te and ((v > entry) if d_ > 0 else (v < entry))]
        if risk <= 0 or not cands:
            i = entry_i
            continue
        tgt = min(cands) if d_ > 0 else max(cands)
        tR = abs(tgt - entry) / risk
        if fixed_R is not None:
            tR = fixed_R
        elif tR < min_tR:
            i = entry_i
            continue
        # walk until stop/target or 16:00 NY of that day
        flat = pd.Timestamp(te).normalize() + pd.Timedelta(hours=16)
        if pd.Timestamp(te) >= flat:
            flat += pd.Timedelta(days=1)
        day_end = np.searchsorted(t, np.datetime64(flat))
        aa = {kk: vv[:max(day_end, entry_i + 1)] for kk, vv in a.items()}
        if REC is not None:
            REC.append((t[entry_i], d_, entry))
        r = walk_R(aa, {"dir": d_, "e_i": entry_i, "risk": risk, "tR": tR, "entry": entry})
        rng = np.random.default_rng(entry_i)
        coin = np.mean([walk_R(aa, {"dir": d_, "e_i": entry_i, "risk": risk, "tR": tR, "entry": entry}, int(rng.choice([-1, 1]))) for _ in range(20)])
        trades.append((r, coin, tR, (a["aopen"][entry_i] - o[entry_i]) / risk))
        # one position at a time: skip ahead to the exit (approx: next 30 min)
        i = entry_i + 30
    return trades


def run_gold_scalp(min_tR: float = 0.0, fixed_R: float | None = None, label: str = "") -> None:
    data = {m: m1_from_ticks(m) for m in TICK_MARKETS}
    data.update({m: m1_from_csv(m) for m in BAR_MARKETS})
    lines = [f"== GOLD_SCALP {label}"]
    pooled = []
    for m, d in data.items():
        if d is None:
            continue
        x = np.array(gold_scalp_market(d, min_tR, fixed_R))
        if not len(x):
            lines.append(f"   {m:<10} no trades")
            continue
        r = x[:, 0]
        pooled += list(r)
        tt = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else 0
        lines.append(f"   {m:<10} {len(r):>4} trades  win {100*(r>0).mean():3.0f}%  avg {r.mean():+.3f}R  t {tt:+.1f}  "
                     f"total {r.sum():+7.1f}R  | target {np.median(x[:,2]):.1f}R  spread {np.median(x[:,3]):.2f}R  | coin {x[:,1].mean():+.3f}R")
    p = np.array(pooled)
    tt = p.mean() / (p.std(ddof=1) / np.sqrt(len(p)))
    lines.append(f"   {'ALL':<10} {len(p):>4} trades  win {100*(p>0).mean():3.0f}%  avg {p.mean():+.3f}R  t {tt:+.1f}  total {p.sum():+.1f}R")
    txt = "\n".join(lines)
    print(txt)
    with open(OUT / "summary.txt", "a", encoding="utf-8") as fh:
        fh.write(txt + "\n\n")


# ====================================================================
# MS_PULLBACK  "ULTIMATE Market Structure Course" (Trading Geek)
#   15-min break of structure = a candle BODY close beyond the latest
#   confirmed 15-min swing (wicks don't count). The strong low = the lowest
#   low between the previous break and this bullish break (mirror for bear).
#   1-hour structure must point the same way.
#   After the break, wait for price to trade back into the strong low's
#   candle (low .. body top) = the demand zone that caused the break; then
#   a 1-min body close above the latest 1-min swing high -> enter next open.
#   stop below the strong low; target = the highest high since the break
#   ("trade from strong structure, target weak structure"). Setup expires if
#   the strong low breaks or after 2 days. One position at a time.
# ====================================================================
def ms_pullback_market(d: pd.DataFrame):
    dn = to_ny(d).reset_index(drop=True)
    h1, m15 = _tf(dn, "60min"), _tf(dn, "15min")
    s1 = _trend_state(h1)
    t = dn.ny.to_numpy()
    k1 = np.searchsorted(h1.end.to_numpy(), t, side="right") - 1
    tr1 = np.where(k1 >= 0, s1[np.clip(k1, 0, None)], 0)
    H, L, O, C = (m15[k].to_numpy() for k in ("high", "low", "open", "close"))
    sh, sl = swings(H, L)
    ends = m15.end.to_numpy()
    breaks = []   # (end_time, dir, strong_extreme, zone_lo, zone_hi, weak_ref_index)
    last_brk = 0
    for i in range(3, len(C)):
        if np.isfinite(sh[i - 1]) and C[i] > sh[i - 1] and O[i] <= sh[i - 1] or (np.isfinite(sh[i - 1]) and min(O[i], C[i]) > sh[i - 1] and C[i - 1] <= sh[i - 1]):
            j = last_brk + int(np.argmin(L[last_brk:i + 1]))
            breaks.append((ends[i], 1, L[j], L[j], max(O[j], C[j]), i))
            last_brk = i
        elif np.isfinite(sl[i - 1]) and C[i] < sl[i - 1] and O[i] >= sl[i - 1] or (np.isfinite(sl[i - 1]) and max(O[i], C[i]) < sl[i - 1] and C[i - 1] >= sl[i - 1]):
            j = last_brk + int(np.argmax(H[last_brk:i + 1]))
            breaks.append((ends[i], -1, H[j], min(O[j], C[j]), H[j], i))
            last_brk = i
    a = {k: dn[k].to_numpy() for k in ("open", "high", "low", "close", "aopen", "ahigh", "alow", "aclose", "mins")}
    o, h, l, c = a["open"], a["high"], a["low"], a["close"]
    msh, msl = swings(h, l)
    trades, busy_until = [], np.datetime64("1970-01-01")
    for bt, d_, strong, zlo, zhi, bi in breaks:
        if np.datetime64(bt) < busy_until:
            continue
        s = np.searchsorted(t, np.datetime64(bt))
        if s >= len(t) or tr1[s] != d_:
            continue
        stop_t = np.datetime64(pd.Timestamp(bt) + pd.Timedelta(days=2))
        weak = h[s] if d_ > 0 else l[s]
        touched, entry_i = False, None
        j = s
        while j < len(t) - 1 and t[j] < stop_t:
            if (d_ > 0 and l[j] < strong) or (d_ < 0 and h[j] > strong):
                break
            if not touched:
                weak = max(weak, h[j]) if d_ > 0 else min(weak, l[j])
                if (d_ > 0 and l[j] <= zhi) or (d_ < 0 and h[j] >= zlo):
                    touched = True
                j += 1
                continue
            lvl = msh[j - 1] if d_ > 0 else msl[j - 1]
            if np.isfinite(lvl) and ((d_ > 0 and min(o[j], c[j]) > lvl and c[j] > lvl and o[j] <= lvl) or (d_ > 0 and c[j] > lvl and c[j - 1] <= lvl)
                                     or (d_ < 0 and c[j] < lvl and c[j - 1] >= lvl)):
                entry_i = j + 1
                break
            j += 1
        if entry_i is None or entry_i >= len(t):
            continue
        entry = a["aopen"][entry_i] if d_ > 0 else o[entry_i]
        risk = (entry - strong) if d_ > 0 else (strong - entry)
        if risk <= 0 or (d_ > 0 and weak <= entry) or (d_ < 0 and weak >= entry):
            continue
        tR = abs(weak - entry) / risk
        flat = pd.Timestamp(t[entry_i]).normalize() + pd.Timedelta(hours=16)
        if pd.Timestamp(t[entry_i]) >= flat:
            flat += pd.Timedelta(days=1)
        end = np.searchsorted(t, np.datetime64(flat))
        aa = {kk: vv[:max(end, entry_i + 1)] for kk, vv in a.items()}
        tr = {"dir": d_, "e_i": entry_i, "risk": risk, "tR": tR, "entry": entry}
        if REC is not None:
            REC.append((t[entry_i], d_, entry))
        r = walk_R(aa, tr)
        rng = np.random.default_rng(entry_i)
        coin = np.mean([walk_R(aa, tr, int(rng.choice([-1, 1]))) for _ in range(20)])
        trades.append((r, coin, tR, (a["aopen"][entry_i] - o[entry_i]) / risk))
        busy_until = np.datetime64(flat)
    return trades


def run_ms() -> None:
    data = {m: m1_from_ticks(m) for m in TICK_MARKETS}
    data.update({m: m1_from_csv(m) for m in BAR_MARKETS})
    lines = ["== MS_PULLBACK (15m body-close break, pullback to strong-low zone, 1m confirm, stop beyond strong low, target weak high)"]
    pooled = []
    for m, d in data.items():
        if d is None:
            continue
        x = np.array(ms_pullback_market(d))
        if not len(x):
            lines.append(f"   {m:<10} no trades")
            continue
        r = x[:, 0]
        pooled += list(r)
        tt = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else 0
        lines.append(f"   {m:<10} {len(r):>4} trades  win {100*(r>0).mean():3.0f}%  avg {r.mean():+.3f}R  t {tt:+.1f}  "
                     f"total {r.sum():+7.1f}R  | target {np.median(x[:,2]):.1f}R  spread {np.median(x[:,3]):.2f}R  | coin {x[:,1].mean():+.3f}R")
    p = np.array(pooled)
    tt = p.mean() / (p.std(ddof=1) / np.sqrt(len(p)))
    lines.append(f"   {'ALL':<10} {len(p):>4} trades  win {100*(p>0).mean():3.0f}%  avg {p.mean():+.3f}R  t {tt:+.1f}  total {p.sum():+.1f}R")
    txt = "\n".join(lines)
    print(txt)
    with open(OUT / "summary.txt", "a", encoding="utf-8") as fh:
        fh.write(txt + "\n\n")
