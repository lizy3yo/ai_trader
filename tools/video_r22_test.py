"""ROUND 22 (2026-11-15): 10 more Trading Lab videos (videos/*.txt). Exact video rules with
the video's own stop/target (A) and the user's usual exits (B), plus a coin-flip null. Engine,
costs and rules for fills are shared with tools/video_r21_test.py (real spread + swap, limit
fills, stop-first, target not counted on the fill bar).

PRE-REGISTERED before any result was seen (zone = "the candle that started the strong move":
the bar before a move whose close gets >= 1.5 ATR beyond that bar within 3 bars):
 PD_SUPPLY   "Turn $100 Into $10,000": trend by structure (close beyond the last swing low =
             new leg down). Leg = swing high -> lowest low. Supply zone = the candle at the leg's
             high. Price must take out an internal swing high formed after the low (liquidity),
             the zone must sit in the PREMIUM half (above 50% of the leg), SELL LIMIT at the zone
             low, stop above the zone, target = the leg low, only if RR >= 2.5. Mirror for longs.
             M15 (video) and H1.
 EQL_SWEEP   "Secret to Technical Analysis": uptrend (close > EMA200), two swing lows within
             0.15 ATR (equal lows) -> price breaks below them -> a strong push up within 8 bars;
             demand zone = the lowest candle of the sweep, BUY LIMIT at its high, stop below it,
             target = the high of the original move (highest high of the 40 bars before the
             equal lows). Mirror for shorts. M15, H1, H4.
 SD_FILTER   "Day Trade As A Complete Beginner": trend side only (EMA200). Valid demand zone =
             its move broke the previous swing high (BOS), NO equal lows in the 10 bars before it
             (inducement) and NO unfilled bullish FVG below it. BUY LIMIT at the zone top, stop
             below the zone, target = the highest high since the zone. Mirror. H1, H4.
 CANDLE_SD   "Candlestick Patterns": price at a demand zone prints a control-shift candle (lower
             wick >= 2 x body and >= 60% of range), the NEXT candle is a strength candle (bullish
             body >= 60% of range and >= 0.7 ATR). BUY LIMIT at the control-shift candle's high,
             stop below the demand zone, target = the nearest supply zone above (else the recent
             high). Mirror. M15, H1.
 ZONE_H4 / ZONE_REFINED  "Do This To INSTANTLY Become More Profitable": H4 demand zone with a
             break of structure. Unrefined: BUY LIMIT at the H4 zone top, stop below the H4 zone.
             Refined: inside that H4 candle, the H1 candle with the lowest low is the refined
             zone; BUY LIMIT at its top, stop below it. Target for both = the highest high since
             the zone. Mirror. H1 bars.
 ORDERFLOW   "The ONLY Orderflow Guide" - PROXY ONLY: CFDs have no real bid/ask volume, so delta
             = up-ticks minus down-ticks of the BID quote per bar (tick rule). At a demand zone:
             absorption candle (negative delta but bullish close), then initiation candle
             (positive delta, bullish close), and CVD divergence (price lower low over the last 8
             bars vs the 8 before, CVD higher low). Enter at the next open, stop below the zone,
             target = the highest high of the last 40 bars. Mirror. M15 from real ticks
             (Jun 30 -> Nov 12 2026, 7 markets).
 MILLION     "The Trading Strategy That Made Him 1.4 Million" (AMD + inverse FVG, NY open): range
             08:00-09:30 NY = accumulation. 09:30-11:30 price breaks the range high (manipulation)
             and leaves a bullish FVG; a later bearish FVG overlapping it with a close below it =
             inverse FVG. SELL LIMIT at the bottom of the inverted bullish gap, stop above the
             manipulation high (+0.1 ATR), half off at 50% of the move from the range low to the
             manipulation high, stop to break-even, rest at the range low; flat 16:00 NY. Mirror.
             First setup per day. M5 (~16 months), all 11 markets (the video trades US stocks).
Pass: pooled t >= 3.0, clearly above the coin, positive in most markets.

  python tools/video_r22_test.py
"""
from __future__ import annotations

import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402

OUT = ROOT / "results/video_r22"
MARKETS = E.MARKETS


# ------------------------------------------------------------------ shared pieces
def zones(B, imp=1.5, nb=3, need_bos=False, k=2, sw=None):
    """Demand (d=+1) / supply (d=-1) zones: (s, d, zlo, zhi, e) with e = bar that confirms."""
    h, l, o, c, atr = B["h"], B["l"], B["o"], B["c"], B["atr"]
    if sw is None:
        sw = E.swings(B, k)
    shp, shi, slp, sli = sw
    out, last = [], {1: -10, -1: -10}
    for s in range(20, B["n"] - nb - 1):
        a = atr[s]
        if not np.isfinite(a):
            continue
        for d in (1, -1):
            if s - last[d] < 3:
                continue
            for e in range(s + 1, s + nb + 1):
                if (d > 0 and c[e] - h[s] >= imp * a) or (d < 0 and l[s] - c[e] >= imp * a):
                    if need_bos:
                        lvl = shp[s] if d > 0 else slp[s]
                        seg = c[s + 1:min(s + 11, B["n"])]
                        if not np.isfinite(lvl) or not ((seg > lvl).any() if d > 0 else (seg < lvl).any()):
                            break
                    out.append((s, d, l[s], h[s], e))
                    last[d] = s
                    break
    return out


def fill_dyn(B, start, life, d, limit, stop, s_idx, rr_min=0.0):
    """Limit order whose target = extreme since s_idx (updated each bar until filled)."""
    h, l, o, sp = B["h"], B["l"], B["o"], B["sp"]
    far = h[s_idx:start].max() if d > 0 else l[s_idx:start].min()
    for j in range(start, min(start + life, B["n"] - 1)):
        if d > 0 and l[j] + sp[j] <= limit:
            fp = min(limit, o[j] + sp[j])
            break
        if d < 0 and h[j] >= limit:
            fp = max(limit, o[j])
            break
        if (d > 0 and l[j] <= stop) or (d < 0 and h[j] + sp[j] >= stop):
            return None
        far = max(far, h[j]) if d > 0 else min(far, l[j])
    else:
        return None
    if (far - fp) * d <= 0 or (fp - stop) * d <= 0 or abs(far - fp) / abs(fp - stop) < rr_min:
        return None
    return j, fp, far


def run_dyn(B, setups, hold=100):
    """setups: (sig_i, start, life, d, limit, stop, s_idx, rr_min). One position at a time,
    taken in FILL order (fixed 2026-11-21, see video_r21_test.run_orders)."""
    fills = []
    for sig_i, start, life, d, limit, stop, s_idx, rr_min in setups:
        if start >= B["n"] - 1:
            continue
        f = fill_dyn(B, start, life, d, limit, stop, s_idx, rr_min)
        if f is not None:
            fills.append((f[0], sig_i, d, f[1], stop, f[2]))
    rows, busy = [], -1
    for fi, sig_i, d, fp, stop, far in sorted(fills, key=lambda x: (x[0], x[1])):
        if fi <= busy:
            continue
        r = E.evaluate(B, fi, fi + hold, d, fp, stop, far, sig_i)
        busy = r.pop("exit_i")
        rows.append(r)
    return rows


# ------------------------------------------------------------------ strategies
def pd_supply(B, k=2, life=96):
    h, l, c, atr = B["h"], B["l"], B["c"], B["atr"]
    shp, shi, slp, sli = E.swings(B, k)
    rows, busy, cands = [], -1, []
    for i in range(30, B["n"] - 2):
        a = atr[i]
        if not np.isfinite(a) or shi[i] < 0 or sli[i] < 0:
            continue
        for d in (-1, 1):
            if d < 0 and not (c[i] < slp[i] and c[i - 1] >= slp[i]):
                continue
            if d > 0 and not (c[i] > shp[i] and c[i - 1] <= shp[i]):
                continue
            ref = shi[i] if d < 0 else sli[i]                 # leg start = last swing high (low)
            p = ref + (int(np.argmax(h[ref:i + 1])) if d < 0 else int(np.argmin(l[ref:i + 1])))
            ext = h[p] if d < 0 else l[p]
            zlo, zhi = l[p], h[p]
            stop = zhi + 0.1 * a if d < 0 else zlo - 0.1 * a
            limit = zlo if d < 0 else zhi
            L = l[i] if d < 0 else h[i]                       # running leg low (high)
            Li, liq, fill = i, False, None
            for j in range(i + 1, min(i + life, B["n"] - 1)):
                # internal swing high (low) after the leg low = liquidity; taken when price trades through it
                if (d < 0 and shi[j] > Li and shp[j] < limit and h[j] > shp[j]) or \
                   (d > 0 and sli[j] > Li and slp[j] > limit and l[j] < slp[j]):
                    liq = True
                touch = (h[j] >= limit) if d < 0 else (l[j] + B["sp"][j] <= limit)
                if touch:
                    if liq:
                        prem = limit >= L + 0.5 * (ext - L) if d < 0 else limit <= L - 0.5 * (L - ext)
                        fp = max(limit, B["o"][j]) if d < 0 else min(limit, B["o"][j] + B["sp"][j])
                        if prem and (fp - L) * (-d) > 0 and abs(fp - L) / abs(stop - fp) >= 2.5:
                            fill = (j, fp)
                    break
                if (d < 0 and h[j] + B["sp"][j] >= stop) or (d > 0 and l[j] <= stop):
                    break                                   # (never reached without touching the limit first)
                if (d < 0 and l[j] < L) or (d > 0 and h[j] > L):
                    L, Li, liq = (l[j] if d < 0 else h[j]), j, False
            if fill:
                cands.append((fill[0], i, d, fill[1], stop, L))
                break
    for fi, i, d, fp, stop, L in sorted(cands):        # take trades in FILL order
        if fi <= busy:
            continue
        r = E.evaluate(B, fi, fi + 192, d, fp, stop, L, i)
        busy = r.pop("exit_i")
        rows.append(r)
    return rows


def eql_sweep(B, k=2):
    h, l, c, atr, e200 = B["h"], B["l"], B["c"], B["atr"], B["ema200"]
    shp, shi, slp, sli = E.swings(B, k)
    setups, used = [], set()
    for i in range(250, B["n"] - 10):
        a = atr[i]
        if not np.isfinite(a):
            continue
        for d in (1, -1):
            idx_arr, lvl_arr = (sli, slp) if d > 0 else (shi, shp)
            b = idx_arr[i]
            if b < 0 or (d, b) in used:
                continue
            # previous swing of the same kind
            prev = idx_arr[:b + k]
            prev = prev[prev < b]
            if len(prev) == 0 or prev.max() < 0:
                continue
            pa = prev.max()
            la, lb = (l[pa], l[b]) if d > 0 else (h[pa], h[b])
            if b - pa < 3 or abs(la - lb) > 0.15 * a:
                continue
            lvl = min(la, lb) if d > 0 else max(la, lb)
            if not ((d > 0 and l[i] < lvl and c[i] > e200[i]) or (d < 0 and h[i] > lvl and c[i] < e200[i])):
                continue
            used.add((d, b))
            for e in range(i, min(i + 8, B["n"] - 1)):
                s = i + (int(np.argmin(l[i:e + 1])) if d > 0 else int(np.argmax(h[i:e + 1])))
                if (d > 0 and c[e] - h[s] >= 1.5 * atr[s]) or (d < 0 and l[s] - c[e] >= 1.5 * atr[s]):
                    tgt_ref = max(pa - 40, 0)
                    limit, stop = (h[s], l[s] - 0.1 * a) if d > 0 else (l[s], h[s] + 0.1 * a)
                    tgt = h[tgt_ref:i].max() if d > 0 else l[tgt_ref:i].min()
                    setups.append((e, e + 1, e + 50, e + 150, d, limit, stop, tgt))
                    break
    return setups


def sd_filter(B):
    h, l, c, atr, e200 = B["h"], B["l"], B["c"], B["atr"], B["ema200"]
    setups = []
    for s, d, zlo, zhi, e in zones(B, need_bos=True):
        a = atr[s]
        if s < 110 or (c[e] - e200[e]) * d <= 0:
            continue
        xs = [x for x in range(s - 10, s) if (l[x] <= l[x - 1] and l[x] <= l[x + 1]) if d > 0] if d > 0 else              [x for x in range(s - 10, s) if h[x] >= h[x - 1] and h[x] >= h[x + 1]]
        lv = (l if d > 0 else h)
        if any(abs(lv[x] - lv[y]) <= 0.1 * a for x in xs for y in xs if y - x >= 2):
            continue                                    # equal lows/highs right before = inducement
        unfilled = False
        for x in range(s - 100, s):
            if d > 0 and l[x] > h[x - 2] and l[x] < zlo and l[x + 1:s + 1].min() > h[x - 2]:
                unfilled = True; break
            if d < 0 and h[x] < l[x - 2] and h[x] > zhi and h[x + 1:s + 1].max() < l[x - 2]:
                unfilled = True; break
        if unfilled:
            continue
        limit, stop = (zhi, zlo - 0.1 * a) if d > 0 else (zlo, zhi + 0.1 * a)
        setups.append((e, e + 1, 100, d, limit, stop, s, 0.0))
    return setups


def candle_sd(B):
    h, l, o, c, atr = B["h"], B["l"], B["o"], B["c"], B["atr"]
    zs = zones(B)
    out = []
    act = {1: [], -1: []}
    zi = 0
    for i in range(30, B["n"] - 3):
        while zi < len(zs) and zs[zi][4] < i:
            s, d, zlo, zhi, e = zs[zi]
            act[d].append((zlo, zhi, e)); act[d] = act[d][-5:]
            zi += 1
        a = atr[i]
        if not np.isfinite(a):
            continue
        rng, body = h[i] - l[i], abs(c[i] - o[i])
        if rng < 0.5 * a:
            continue
        lw, uw = min(o[i], c[i]) - l[i], h[i] - max(o[i], c[i])
        j = i + 1
        rj, bj = h[j] - l[j], abs(c[j] - o[j])
        for d in (1, -1):
            wick = lw if d > 0 else uw
            if not (wick >= 2 * body and wick >= 0.6 * rng):
                continue
            if not (((c[j] > o[j]) if d > 0 else (c[j] < o[j])) and bj >= 0.6 * rj and bj >= 0.7 * a):
                continue
            hit = [z for z in act[d] if (l[i] <= z[1] and c[i] > z[0]) if d > 0] if d > 0 else \
                  [z for z in act[d] if (h[i] >= z[0] and c[i] < z[1])]
            if not hit:
                continue
            zlo, zhi, _ = hit[-1]
            limit = h[i] if d > 0 else l[i]
            stop = zlo - 0.1 * a if d > 0 else zhi + 0.1 * a
            opp = [z for z in act[-d] if (z[0] > limit if d > 0 else z[1] < limit)]
            if opp:
                tgt = min(z[0] for z in opp) if d > 0 else max(z[1] for z in opp)
            else:
                tgt = h[max(i - 50, 0):i].max() if d > 0 else l[max(i - 50, 0):i].min()
            out.append((j, j + 1, j + 30, j + 130, d, limit, stop, tgt))
    return out


def zone_refine(B1):
    """H4 zones from H1 bars; returns (unrefined setups, refined setups) on H1 bars."""
    t1 = B1["t"]
    x = pd.DataFrame({"t": t1, "open": B1["o"], "high": B1["h"], "low": B1["l"], "close": B1["c"], "sp": B1["sp"]})
    g = x.set_index("t").resample("4h", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "sp": "max"}).dropna()
    o4, h4, l4, c4 = (g[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[c4[0], c4[:-1]]
    tr = np.maximum(h4 - l4, np.maximum(abs(h4 - pc), abs(l4 - pc)))
    B4 = {"t": g.index.to_numpy(), "o": o4, "h": h4, "l": l4, "c": c4, "n": len(g),
          "atr": pd.Series(tr).rolling(14).mean().to_numpy()}
    A, R = [], []
    for s, d, zlo, zhi, e in zones(B4, need_bos=True):
        i0 = int(np.searchsorted(t1, B4["t"][s]))
        i1 = int(np.searchsorted(t1, B4["t"][s] + np.timedelta64(4, "h")))
        ie = int(np.searchsorted(t1, B4["t"][e] + np.timedelta64(4, "h")))   # zone known after bar e closes
        if i1 <= i0 or ie >= B1["n"] - 2:
            continue
        a4 = B4["atr"][s]
        r = i0 + (int(np.argmin(B1["l"][i0:i1])) if d > 0 else int(np.argmax(B1["h"][i0:i1])))
        if d > 0:
            A.append((ie - 1, ie, 100, 1, zhi, zlo - 0.05 * a4, i0, 0.0))
            R.append((ie - 1, ie, 100, 1, B1["h"][r], B1["l"][r] - 0.05 * a4, i0, 0.0))
        else:
            A.append((ie - 1, ie, 100, -1, zlo, zhi + 0.05 * a4, i0, 0.0))
            R.append((ie - 1, ie, 100, -1, B1["l"][r], B1["h"][r] + 0.05 * a4, i0, 0.0))
    return A, R


# ------------------------------------------------------------------ order-flow proxy
def tick_m15(m: str):
    fs = sorted(glob.glob(str(ROOT / f"data/ticks/{m.lower()}_*.npz")))
    if len(fs) < 30:
        return None
    parts = []
    for f in fs:
        z = np.load(f)
        if len(z["bid"]) < 10:
            continue
        b = z["bid"]
        db = np.sign(np.diff(b, prepend=b[0]))
        parts.append(pd.DataFrame({"t": pd.to_datetime(z["time_msc"], unit="ms"), "bid": b,
                                   "sp": z["ask"] - b, "dl": db}))
    d = pd.concat(parts, ignore_index=True)
    # tick time is broker server time (Europe/Athens) like the bar files
    ny = d.t.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d = d.assign(ny=ny.dt.tz_localize(None)).dropna(subset=["ny"]).set_index("ny")
    g = d.resample("15min", label="left", closed="left").agg(
        {"bid": ["first", "max", "min", "last"], "sp": "median", "dl": "sum"}).dropna()
    g.columns = ["open", "high", "low", "close", "sp", "delta"]
    C = E.costs(m)
    floor = C["floor"] * (g.open / C["ref"] if C["ref"] > 0 else 1.0)
    sp = np.maximum(g.sp.to_numpy() * 1.3, floor.to_numpy())
    o, h, l, c = (g[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    day = g.index.normalize().to_numpy()
    return {"m": m, "t": g.index.to_numpy(), "o": o, "h": h, "l": l, "c": c, "sp": sp,
            "atr": pd.Series(tr).rolling(14).mean().to_numpy(),
            "ema200": pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy(),
            "ema50": pd.Series(c).ewm(span=50, adjust=False).mean().to_numpy(),
            "day": day, "dayi": day.astype("datetime64[D]").astype(np.int64), "C": C, "n": len(g),
            "delta": g.delta.to_numpy(float)}


def orderflow(B):
    h, l, o, c, atr, dl = B["h"], B["l"], B["o"], B["c"], B["atr"], B["delta"]
    cvd = np.cumsum(dl)
    zs = zones(B)
    act = {1: [], -1: []}
    zi, out = 0, []
    for i in range(20, B["n"] - 2):
        while zi < len(zs) and zs[zi][4] < i:
            s, d, zlo, zhi, e = zs[zi]
            act[d].append((zlo, zhi)); act[d] = act[d][-5:]
            zi += 1
        a = atr[i]
        if not np.isfinite(a):
            continue
        j = i - 1                                       # absorption = bar j, initiation = bar i
        for d in (1, -1):
            if d > 0:
                ok = dl[j] < 0 and c[j] > o[j] and dl[i] > 0 and c[i] > o[i]
                div = l[i - 7:i + 1].min() < l[i - 15:i - 7].min() and cvd[i - 7:i + 1].min() > cvd[i - 15:i - 7].min()
                hit = [z for z in act[1] if l[j] <= z[1] and c[j] > z[0]]
            else:
                ok = dl[j] > 0 and c[j] < o[j] and dl[i] < 0 and c[i] < o[i]
                div = h[i - 7:i + 1].max() > h[i - 15:i - 7].max() and cvd[i - 7:i + 1].max() < cvd[i - 15:i - 7].max()
                hit = [z for z in act[-1] if h[j] >= z[0] and c[j] < z[1]]
            if not (ok and div and hit):
                continue
            zlo, zhi = hit[-1]
            stop = zlo - 0.1 * a if d > 0 else zhi + 0.1 * a
            tgt = h[i - 40:i + 1].max() if d > 0 else l[i - 40:i + 1].min()
            out.append((i, i + 1, i + 1, i + 97, d, None, stop, tgt))
    return out


def walk_partial(B, fi, end, d, entry, stop, tp1, tp2):
    risk = abs(entry - stop)
    px, ex = E.walk(B, fi, end, d, entry, stop, tp1)
    if px != tp1 or ex >= end:
        if px == tp1:
            return 0.5 * (tp1 - entry) * d / risk + 0.5 * ((B["c"][end] + (0 if d > 0 else B["sp"][end])) - entry) * d / risk, end
        return (px - entry) * d / risk, ex
    px2, ex2 = E.walk(B, ex + 1, end, d, entry, entry, tp2, skip_tp_first=False)
    return 0.5 * (tp1 - entry) * d / risk + 0.5 * (px2 - entry) * d / risk, ex2


def million(B):
    h, l, c, atr, t = B["h"], B["l"], B["c"], B["atr"], B["t"]
    mins = ((t - t.astype("datetime64[D]")).astype("timedelta64[m]").astype(int))
    dayi = B["dayi"]
    starts = np.flatnonzero(np.r_[True, dayi[1:] != dayi[:-1]])
    ends = np.r_[starts[1:] - 1, B["n"] - 1]
    rows, busy = [], -1
    for s0, e0 in zip(starts, ends):
        acc = [i for i in range(s0, e0 + 1) if 480 <= mins[i] < 570]
        win = [i for i in range(s0, e0 + 1) if 570 <= mins[i] < 690]
        flat = [i for i in range(s0, e0 + 1) if mins[i] < 960]
        if len(acc) < 10 or len(win) < 12 or not flat:
            continue
        end = flat[-1]
        ah, al = h[acc].max(), l[acc].min()
        a = atr[acc[-1]]
        if not np.isfinite(a):
            continue
        done = False
        for d in (-1, 1):                    # -1: manipulation up -> short
            brk = next((i for i in win if (h[i] > ah if d < 0 else l[i] < al)), None)
            if brk is None:
                continue
            gaps, setup = [], None
            for y in range(brk, win[-1] + 1):
                if d < 0 and l[y] > h[y - 2]:
                    gaps.append((h[y - 2], l[y]))
                if d > 0 and h[y] < l[y - 2]:
                    gaps.append((h[y], l[y - 2]))
                inv = (h[y] < l[y - 2]) if d < 0 else (l[y] > h[y - 2])
                if inv and gaps:
                    zb, zt = (h[y], l[y - 2]) if d < 0 else (h[y - 2], l[y])
                    for gb, gt in reversed(gaps):
                        if zb <= gt and zt >= gb and ((c[y] < gb) if d < 0 else (c[y] > gt)):
                            mx = h[brk:y + 1].max() if d < 0 else l[brk:y + 1].min()
                            limit = gb if d < 0 else gt
                            stop = mx + 0.1 * a if d < 0 else mx - 0.1 * a
                            base = al if d < 0 else ah
                            tp1 = mx - 0.5 * (mx - base) if d < 0 else mx + 0.5 * (base - mx)
                            setup = (y, limit, stop, tp1, base)
                            break
                if setup:
                    break
            if not setup or setup[0] <= busy:
                continue
            y, limit, stop, tp1, tp2 = setup
            if (limit - tp1) * (-d) <= 0 or (stop - limit) * (-d) <= 0:
                continue
            fi, fp = E.fill_limit(B, y + 1, end, d, limit, stop, tp1)
            if fi is None or (fp - stop) * d <= 0 or (tp1 - fp) * d <= 0:
                continue
            rA, ex = walk_partial(B, fi, end, d, fp, stop, tp1, tp2)
            r = E.evaluate(B, fi, end, d, fp, stop, tp1, y)
            r.pop("exit_i")
            r["R"] = rA
            busy = ex
            rows.append(r)
            done = True
            break
        if done:
            continue
    return rows


# ------------------------------------------------------------------ main
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    def add(rs, rule, tf, m):
        for r in rs:
            r.update(rule=rule, tf=tf, market=m)
            rows.append(r)

    for m in MARKETS:
        for tf in ("m15", "h1"):
            B = E.load(m, tf)
            if B is not None:
                add(pd_supply(B), "PD_SUPPLY  ($100 -> $10k: premium supply + liquidity, RR>=2.5)", tf.upper(), m)
        for tf in ("m15", "h1", "h4"):
            B = E.load(m, tf)
            if B is not None:
                add(E.run_orders(B, eql_sweep(B)), "EQL_SWEEP  (Secret to TA: equal-lows sweep + demand)", tf.upper(), m)
        for tf in ("h1", "h4"):
            B = E.load(m, tf)
            if B is not None:
                add(run_dyn(B, sd_filter(B)), "SD_FILTER  (Day Trade Beginner: BOS, no inducement, no FVG)", tf.upper(), m)
        for tf in ("m15", "h1"):
            B = E.load(m, tf)
            if B is not None:
                add(E.run_orders(B, candle_sd(B)), "CANDLE_SD  (Candlesticks: control shift + strength at zone)", tf.upper(), m)
        B1 = E.load(m, "h1")
        if B1 is not None:
            A, R = zone_refine(B1)
            add(run_dyn(B1, A), "ZONE_H4    (Instantly Profitable: plain H4 zone)", "H4", m)
            add(run_dyn(B1, R), "ZONE_REFINED (Instantly Profitable: H1-refined zone)", "H4>H1", m)
        B5 = E.load(m, "m5")
        if B5 is not None:
            add(million(B5), "MILLION    ($1.4M: NY-open AMD + inverse FVG, half at 50%, BE)", "M5", m)
        BT = tick_m15(m)
        if BT is not None:
            add(E.run_orders(BT, orderflow(BT)), "ORDERFLOW  (proxy: absorption + initiation + CVD divergence)", "M15", m)
        print(f"[r22] {m} done ({len(rows)} rows)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "trades.csv", index=False)
    L = ["ROUND 22 - Trading Lab videos, exact rules (A = video stop/target, B = usual exits: 1.5 ATR stop,",
         "2R target, EMA200 direction). Real spread + swap, stop-first. coin = random side, same geometry.\n"]
    for (rule, tf), g in df.groupby(["rule", "tf"], sort=False):
        L.append(f"== {rule}  [{tf}]")
        for lab, col in (("A video exits", "R"), ("B usual exits", "R_usual")):
            n, mu, t, w = E.stats(g[col].to_numpy(float))
            gg = g[np.isfinite(g[col])]
            if n < 3:
                L.append(f"   {lab}: {n} trades")
                continue
            mp = gg.groupby("market")[col].mean()
            half = gg.sort_values("ny")
            h1, h2 = half[col].iloc[:len(half) // 2].mean(), half[col].iloc[len(half) // 2:].mean()
            L.append(f"   {lab}: {n:>5} trades  win {100*w:3.0f}%  avg {mu:+.3f}R  t {t:+5.1f}  total {gg[col].sum():+7.1f}R"
                     f"  | 1st half {h1:+.3f} 2nd half {h2:+.3f} | markets + {int((mp > 0).sum())}/{len(mp)}")
        L.append(f"   coin flip on the same entries: {g.coin.mean():+.3f}R | median reward:risk {g.rr.median():.2f}"
                 f" | median spread {g.cost.median():.2f}R | {g.ny.min():%Y-%m} -> {g.ny.max():%Y-%m}")
        best = g.groupby("market").R.agg(["count", "mean"])
        best = best[best["count"] >= 20].sort_values("mean")
        if len(best):
            L.append(f"   best market (video exits): {best.index[-1]} {best['mean'].iloc[-1]:+.3f}R on {int(best['count'].iloc[-1])} trades;"
                     f" worst: {best.index[0]} {best['mean'].iloc[0]:+.3f}R")
        L.append("")
    txt = "\n".join(L)
    print(txt)
    (OUT / "summary.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
