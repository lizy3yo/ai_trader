"""ROUND 21 (2026-11-15): 11 Trading Lab videos sent by the user, transcribed to videos/*.txt.
This file tests the multi-step / limit-order rules EXACTLY as the videos describe them
(version A = video's own stop and target) and with the user's usual exits (version B).
Bar-only rules (volume, volume profile, indicator tier list) run through tools/factory.py
(bot/strategies/vid_r21.py); the presidential cycle and DCA claims are checked in
tools/video_r21_invest.py.

PRE-REGISTERED before any result was seen:
 LIQ_RANGE   "Only Liquidity Guide": 20-bar range no wider than 3 x ATR(14) = consolidation.
             A bar trades above the range high -> SHORT at the next open, target = range low;
             below the range low -> LONG, target = range high. Stop (not given) = the break
             bar's extreme + 0.25 ATR. Max hold 48 bars. M15, H1, H4.
 LIQ_SUPPLY  "Day Trading Explained": sweep = new 20-bar high; within 6 bars a strong
             bearish candle (body >= 1 ATR). Supply zone = the FIRST candle of that down
             move. SELL LIMIT at the zone's low, stop above the sweep high (+0.1 ATR),
             target = the low of the down move (the demand area). Mirror for longs.
             Order lives 30 bars. H4 (as in the video) and H1.
 PULLBACK    "Stop Taking Trades Until You See This Pullback": structure flips only when a
             candle CLOSES beyond the VALID low/high (the swing that broke the previous
             high/low). The break must be sharp (>= 2 ATR within 10 bars). Zone = the candle
             where the break move started (the peak/trough). Limit at the zone edge, stop
             just beyond the zone (+0.1 ATR), target = the previous low/high (the extreme
             of the break move). Order lives 30 bars. H4 and H1.
 FIB_FVG     "Only Fibonacci Guide": H4 trend (close vs EMA50) + unfilled H4 fair value gap
             in that direction. On M15: price sweeps an M15 swing low while entering the gap,
             then a close above the last M15 swing high (change of character). Fib from the
             sweep low to the high since the ChoCH; BUY LIMIT at the 0.706 level, stop below
             the sweep low, target = that high. Order lives 48 M15 bars. Mirror for shorts.
 PDH_FVG     "Most Profitable Strategy": previous NY day's high/low. Price breaks the PDL ->
             look for longs: an M5 close above the latest swing high that sits ABOVE the PDL
             (break of structure), fair value gap left in that leg, BUY LIMIT at the top of
             the gap, stop below the sweep low, target = PDH, only if RR >= 2.5. Mirror for
             shorts. Flat at the end of the NY day. M5 (~16 months).
 ONE_CANDLE  "Top 3 Strategies" #2: previous NY day candle green -> bullish. Price dips below
             that candle's OPEN, then an M30 body close above the latest swing high, FVG in
             the leg, BUY LIMIT at the top of the gap, stop below the dip low, target = that
             candle's CLOSE. Red -> mirror. Flat at the end of the NY day. M30 (from M15).
 FIB_GZ      "Top 3 Strategies" #3: confirmed swing low -> swing high leg (>= 3 ATR), price
             above EMA200. Golden zone = 0.618-0.79 retracement; a bullish FVG of the leg
             must overlap it. BUY LIMIT at the top of the overlap, stop below the 0.79 level
             (-0.1 ATR), target = the swing high. Mirror for shorts. H1 and M15.
 Version B (usual exits): the same fill (bar and price) but stop = 1.5 x ATR(14), target
             = 2 x stop, and only in the direction of EMA200 on that timeframe.
 Null:       at the fill bar's open, the same stop distance and target multiple, side by a
             coin: exact expectation 0.5 x (long R + short R).
 Costs:      bid bars; ask = bid + max(recorded spread, today's spread floor scaled to price)
             from research_<market>.yaml; swap per night from the same file. Stop first when
             stop and target are inside one bar; target not counted on the fill bar.
 Pass:       pooled t >= 3.0 AND clearly above the coin AND positive in most markets. A pass
             is only a candidate for a held-out test.

  python tools/video_r21_test.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "results/video_r21"
MARKETS = ["US100Cash", "US500Cash", "GOLD", "BTCUSD", "EURUSD", "GBPUSD", "USDJPY",
           "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
YAML = {"GOLD": "research_gold.yaml", "US500Cash": "research_us500.yaml",
        "US100Cash": "research_us100.yaml", "BTCUSD": "research_btc.yaml", "ETHUSD": "research_eth.yaml"}
BIG = 10 ** 9


# ------------------------------------------------------------------ data
def costs(m: str) -> dict:
    y = yaml.safe_load((ROOT / YAML.get(m, f"research_{m.lower()}.yaml")).read_text(encoding="utf-8"))["backtest"]
    point = json.loads((ROOT / f"data/{m.lower()}_econ.json").read_text(encoding="utf-8"))["point"]
    return {"point": point, "floor": y["spread_points"] * point, "ref": float(y.get("spread_ref_price", 0) or 0),
            "swl": y.get("swap_long_points", 0) * point, "sws": y.get("swap_short_points", 0) * point,
            "swref": float(y.get("swap_ref_price", 0) or 0)}


def load(m: str, tf: str, resample: str | None = None) -> dict | None:
    p = ROOT / f"data/{m.lower()}_{tf}.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p, parse_dates=["time"])
    ny = d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    d["ny"] = ny.dt.tz_localize(None)
    d = d.dropna(subset=["ny"]).sort_values("ny").reset_index(drop=True)
    if m not in ("GOLD", "BTCUSD", "US500Cash", "US100Cash"):
        d = d[d.ny >= "1999-01-01"].reset_index(drop=True)   # pre-1999 FX bars are partly flat (added 2026-11-22)
    C = costs(m)
    d["sp"] = d.spread * C["point"]
    if resample:
        x = d.set_index("ny")
        d = x.resample(resample, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "sp": "max"}).dropna().reset_index()
    floor = C["floor"] * (d.open / C["ref"] if C["ref"] > 0 else 1.0)
    sp = np.maximum(d.sp.to_numpy(), floor.to_numpy())
    o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    day = d.ny.dt.normalize().to_numpy()
    return {"m": m, "t": d.ny.to_numpy(), "o": o, "h": h, "l": l, "c": c, "sp": sp, "atr": atr,
            "ema200": pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy(),
            "ema50": pd.Series(c).ewm(span=50, adjust=False).mean().to_numpy(),
            "day": day, "dayi": (day.astype("datetime64[D]").astype(np.int64)), "C": C, "n": len(d)}


def swings(B: dict, k: int):
    """Latest swing high/low CONFIRMED by the close of bar i (k bars each side)."""
    h, l, n = B["h"], B["l"], B["n"]
    shp, shi, slp, sli = (np.full(n, np.nan), np.full(n, -1), np.full(n, np.nan), np.full(n, -1))
    cur_hp = cur_lp = np.nan
    cur_hi = cur_li = -1
    for i in range(n):
        p = i - k
        if p >= k:
            if h[p] > h[p - k:p].max() and h[p] >= h[p + 1:i + 1].max():
                cur_hp, cur_hi = h[p], p
            if l[p] < l[p - k:p].min() and l[p] <= l[p + 1:i + 1].min():
                cur_lp, cur_li = l[p], p
        shp[i], shi[i], slp[i], sli[i] = cur_hp, cur_hi, cur_lp, cur_li
    return shp, shi.astype(int), slp, sli.astype(int)


# ------------------------------------------------------------------ trade walking
def walk(B, fill_i, end, d, entry, stop, tgt, skip_tp_first=True):
    """Exit price/index of a trade filled at bar fill_i (stop checked on the fill bar,
    target from the next bar). end = last bar index (flat at its close)."""
    end = min(end, B["n"] - 1)
    if end < fill_i:
        end = fill_i
    sp = B["sp"][fill_i:end + 1]
    if d > 0:
        lo, hi, cl = B["l"][fill_i:end + 1], B["h"][fill_i:end + 1], B["c"][fill_i:end + 1]
    else:
        lo, hi, cl = B["l"][fill_i:end + 1] + sp, B["h"][fill_i:end + 1] + sp, B["c"][fill_i:end + 1] + sp
    s_hit = (lo <= stop) if d > 0 else (hi >= stop)
    t_hit = (hi >= tgt) if d > 0 else (lo <= tgt)
    if skip_tp_first:
        t_hit[0] = False
    js = int(np.argmax(s_hit)) if s_hit.any() else BIG
    jt = int(np.argmax(t_hit)) if t_hit.any() else BIG
    if js <= jt and js < BIG:
        if js == 0:
            px = stop
        else:
            op = B["o"][fill_i + js] + (0.0 if d > 0 else B["sp"][fill_i + js])
            px = min(stop, op) if d > 0 else max(stop, op)
        return px, fill_i + js
    if jt < BIG:
        return tgt, fill_i + jt
    return cl[-1], end


def trade_R(B, fill_i, end, d, entry, stop, tgt, skip_tp_first=True):
    px, ex = walk(B, fill_i, end, d, entry, stop, tgt, skip_tp_first)
    risk = abs(entry - stop)
    C = B["C"]
    nights = int(B["dayi"][ex] - B["dayi"][fill_i])
    sw = (C["swl"] if d > 0 else C["sws"]) * (entry / C["swref"] if C["swref"] > 0 else 1.0) * nights
    return ((px - entry) * d + sw) / risk, ex


def fill_limit(B, start, expire, d, limit, stop, tgt):
    """First bar in [start, expire] whose price reaches the limit. Cancel if the target is
    reached first. Returns (fill_i, fill_px) or (None, None)."""
    for j in range(start, min(expire, B["n"] - 1) + 1):
        if d > 0:
            ask_lo = B["l"][j] + B["sp"][j]
            if ask_lo <= limit:
                return j, min(limit, B["o"][j] + B["sp"][j])
            if B["h"][j] >= tgt:
                return None, None
        else:
            if B["h"][j] >= limit:
                return j, max(limit, B["o"][j])
            if B["l"][j] + B["sp"][j] <= tgt:
                return None, None
    return None, None


def evaluate(B, fill_i, end, d, entry, stop, tgt, sig_i):
    """Version A, version B and the coin for one filled trade. Returns a row dict."""
    rA, ex = trade_R(B, fill_i, end, d, entry, stop, tgt)
    risk = abs(entry - stop)
    rr = abs(tgt - entry) / risk
    a = B["atr"][max(fill_i - 1, 0)]
    rB = np.nan
    if np.isfinite(a) and a > 0 and (B["c"][sig_i] - B["ema200"][sig_i]) * d > 0:
        rB, _ = trade_R(B, fill_i, end, d, entry, entry - d * 1.5 * a, entry + d * 3.0 * a)
    # coin: the same geometry from the fill bar open, either side
    oL, oS = B["o"][fill_i] + B["sp"][fill_i], B["o"][fill_i]
    rl, _ = trade_R(B, fill_i, end, 1, oL, oL - risk, oL + rr * risk)
    rs, _ = trade_R(B, fill_i, end, -1, oS, oS + risk, oS - rr * risk)
    return {"ny": pd.Timestamp(B["t"][fill_i]), "dir": d, "R": rA, "R_usual": rB, "coin": 0.5 * (rl + rs),
            "rr": rr, "cost": B["sp"][fill_i] / risk, "exit_i": ex}


def run_orders(B, orders):
    """orders: (sig_i, start, expire, end, d, limit|None, stop, tgt), one position at a time.
    Every order's fill is found first; trades are then taken in FILL order (taking them in
    order-placement order let a later-filling order block earlier fills, which used future
    information and tended to drop losing trades; fixed 2026-11-21)."""
    fills = []
    for sig_i, start, expire, end, d, limit, stop, tgt in orders:
        if start >= B["n"]:
            continue
        if limit is None:
            fi = start
            fp = B["o"][fi] + (B["sp"][fi] if d > 0 else 0.0)
        else:
            fi, fp = fill_limit(B, start, expire, d, limit, stop, tgt)
            if fi is None:
                continue
        if (fp - stop) * d <= 0 or (tgt - fp) * d <= 0:
            continue
        fills.append((fi, sig_i, end, d, fp, stop, tgt))
    rows, busy = [], -1
    for fi, sig_i, end, d, fp, stop, tgt in sorted(fills, key=lambda x: (x[0], x[1])):
        if fi <= busy:
            continue
        r = evaluate(B, fi, max(end, fi), d, fp, stop, tgt, sig_i)
        busy = r.pop("exit_i")
        rows.append(r)
    return rows


# ------------------------------------------------------------------ strategies
def liq_range(B, N=20, W=3.0, hold=48):
    h, l, o, atr = B["h"], B["l"], B["o"], B["atr"]
    out = []
    for i in range(N + 14, B["n"] - 1):
        hh, ll, a = h[i - N:i].max(), l[i - N:i].min(), atr[i - 1]
        if not np.isfinite(a) or hh - ll > W * a:
            continue
        up, dn = h[i] > hh, l[i] < ll
        if up == dn:
            continue
        if up:
            out.append((i, i + 1, i + 1, i + 1 + hold, -1, None, h[i] + 0.25 * a, ll))
        else:
            out.append((i, i + 1, i + 1, i + 1 + hold, 1, None, l[i] - 0.25 * a, hh))
    return out


def liq_supply(B, N=20, look=6, life=30, hold=60):
    h, l, o, c, atr = B["h"], B["l"], B["o"], B["c"], B["atr"]
    out = []
    for i in range(N + 14, B["n"] - look - 1):
        a = atr[i]
        if not np.isfinite(a):
            continue
        for d in (-1, 1):                       # -1: sweep high -> short; +1: sweep low -> long
            if d < 0 and not h[i] > h[i - N:i].max():
                continue
            if d > 0 and not l[i] < l[i - N:i].min():
                continue
            for j in range(i + 1, i + look + 1):
                body = (o[j] - c[j]) * (-d)        # >0 = candle in the trade direction
                if body * 1 >= atr[j] and ((c[j] < o[j]) if d < 0 else (c[j] > o[j])):
                    s = j
                    while s - 1 >= i and ((c[s - 1] < o[s - 1]) if d < 0 else (c[s - 1] > o[s - 1])):
                        s -= 1
                    if d < 0:
                        zone_lo, ext = l[s], h[i:j + 1].max()
                        if not c[j] < zone_lo:
                            break
                        tgt = l[s:j + 1].min()
                        out.append((j, j + 1, j + life, j + life + hold, -1, zone_lo, ext + 0.1 * a, tgt))
                    else:
                        zone_hi, ext = h[s], l[i:j + 1].min()
                        if not c[j] > zone_hi:
                            break
                        tgt = h[s:j + 1].max()
                        out.append((j, j + 1, j + life, j + life + hold, 1, zone_hi, ext - 0.1 * a, tgt))
                    break
    return out


def pullback(B, k=2, life=30, hold=60):
    h, l, c, atr = B["h"], B["l"], B["c"], B["atr"]
    shp, shi, slp, sli = swings(B, k)
    out = []
    trend, vlo, vlo_i, vhi, vhi_i = 0, np.nan, -1, np.nan, -1
    for i in range(20, B["n"] - 1):
        a = atr[i]
        if not np.isfinite(a) or shi[i] < 0 or sli[i] < 0:
            continue
        if trend == 0:
            if c[i] > shp[i]:
                j = shi[i] + int(np.argmin(l[shi[i]:i + 1])); trend, vlo, vlo_i = 1, l[j], j
            elif c[i] < slp[i]:
                j = sli[i] + int(np.argmax(h[sli[i]:i + 1])); trend, vhi, vhi_i = -1, h[j], j
        elif trend == 1:
            if c[i] < vlo:                                  # CLOSE below the valid low: downtrend
                p = vlo_i + int(np.argmax(h[vlo_i:i + 1]))  # where the down move started
                if i - p <= 10 and h[p] - c[i] >= 2 * a:
                    out.append((i, i + 1, i + life, i + life + hold, -1, l[p], h[p] + 0.1 * a, l[p:i + 1].min()))
                trend, vhi, vhi_i = -1, h[p], p
            elif shi[i] > vlo_i and c[i] > shp[i]:          # broke the previous high: low moves up
                j = shi[i] + int(np.argmin(l[shi[i]:i + 1])); vlo, vlo_i = l[j], j
        else:
            if c[i] > vhi:                                  # CLOSE above the valid high: uptrend
                p = vhi_i + int(np.argmin(l[vhi_i:i + 1]))
                if i - p <= 10 and c[i] - l[p] >= 2 * a:
                    out.append((i, i + 1, i + life, i + life + hold, 1, h[p], l[p] - 0.1 * a, h[p:i + 1].max()))
                trend, vlo, vlo_i = 1, l[p], p
            elif sli[i] > vhi_i and c[i] < slp[i]:
                j = sli[i] + int(np.argmax(h[sli[i]:i + 1])); vhi, vhi_i = h[j], j
    return out


def fvg_in_leg(B, a, b, d):
    """Most recent fair value gap in bars a..b in direction d: (bottom, top) or None."""
    h, l = B["h"], B["l"]
    for x in range(b, max(a + 2, 2) - 1, -1):
        if d > 0 and l[x] > h[x - 2]:
            return h[x - 2], l[x]
        if d < 0 and h[x] < l[x - 2]:
            return h[x], l[x - 2]
    return None


def sweep_bos_fvg(B, levels, rr_min, k=2):
    """PDH_FVG / ONE_CANDLE engine. levels(day_index) -> (sweep_long, tp_long, sweep_short,
    tp_short) or None; a side is skipped when its sweep level is nan."""
    h, l, c, o = B["h"], B["l"], B["c"], B["o"]
    shp, shi, slp, sli = swings(B, k)
    dayi = B["dayi"]
    starts = np.flatnonzero(np.r_[True, dayi[1:] != dayi[:-1]])
    ends = np.r_[starts[1:] - 1, B["n"] - 1]
    out = []
    for di in range(1, len(starts)):
        lv = levels(di, starts, ends)
        if lv is None:
            continue
        s0, e0 = starts[di], ends[di]
        for d, sweep_lv, tp in ((1, lv[0], lv[1]), (-1, lv[2], lv[3])):
            if not np.isfinite(sweep_lv):
                continue
            ext, ext_i = None, -1
            for i in range(s0, e0):
                if ext is None:
                    if (d > 0 and l[i] < sweep_lv) or (d < 0 and h[i] > sweep_lv):
                        ext, ext_i = (l[i], i) if d > 0 else (h[i], i)
                    continue
                if d > 0 and l[i] < ext:
                    ext, ext_i = l[i], i
                if d < 0 and h[i] > ext:
                    ext, ext_i = h[i], i
                lvl = shp[i] if d > 0 else slp[i]
                if not np.isfinite(lvl):
                    continue
                # break of structure: body CLOSE beyond a swing that sits beyond the liquidity
                if d > 0 and c[i] > lvl and lvl > sweep_lv and c[i] > o[i]:
                    g = fvg_in_leg(B, ext_i, i, 1)
                elif d < 0 and c[i] < lvl and lvl < sweep_lv and c[i] < o[i]:
                    g = fvg_in_leg(B, ext_i, i, -1)
                else:
                    continue
                if g is None:
                    break
                limit = g[1] if d > 0 else g[0]
                stop = ext
                if (tp - limit) * d <= 0 or (limit - stop) * d <= 0:
                    break
                if abs(tp - limit) / abs(limit - stop) < rr_min:
                    break
                out.append((i, i + 1, e0, e0, d, limit, stop, tp))
                break
    return out


def pdh_fvg(B):
    def lv(di, starts, ends):
        ps, pe = starts[di - 1], ends[di - 1]
        if pe - ps < 20:
            return None
        pdh, pdl = B["h"][ps:pe + 1].max(), B["l"][ps:pe + 1].min()
        return pdl, pdh, pdh, pdl
    return sweep_bos_fvg(B, lv, 2.5)


def one_candle(B):
    def lv(di, starts, ends):
        ps, pe = starts[di - 1], ends[di - 1]
        if pe - ps < 8:
            return None
        po, pc = B["o"][ps], B["c"][pe]
        if pc > po:
            return po, pc, np.nan, np.nan
        if pc < po:
            return np.nan, np.nan, po, pc
        return None
    return sweep_bos_fvg(B, lv, 0.0)


def fib_gz(B, k=3, life=50, hold=100):
    h, l, c, atr, e200 = B["h"], B["l"], B["c"], B["atr"], B["ema200"]
    shp, shi, slp, sli = swings(B, k)
    out, done = [], set()
    for i in range(250, B["n"] - 1):
        a = atr[i]
        if not np.isfinite(a) or shi[i] < 0 or sli[i] < 0:
            continue
        hi_i, lo_i = shi[i], sli[i]
        key = (hi_i, lo_i)
        if key in done or i - max(hi_i, lo_i) != k:     # act once, when the leg's last swing confirms
            continue
        done.add(key)
        H, L = h[hi_i], l[lo_i]
        R = H - L
        if R < 3 * a:
            continue
        if lo_i < hi_i and c[i] > e200[i]:                # up leg
            z_top, z_bot = H - 0.618 * R, H - 0.79 * R
            g = None
            for x in range(hi_i, lo_i + 1, -1):
                if l[x] > h[x - 2] and l[x] >= z_bot and h[x - 2] <= z_top:
                    g = (h[x - 2], l[x]); break
            if g is None:
                continue
            limit = min(g[1], z_top)
            out.append((i, i + 1, i + life, i + life + hold, 1, limit, z_bot - 0.1 * a, H))
        elif hi_i < lo_i and c[i] < e200[i]:              # down leg
            z_bot, z_top = L + 0.618 * R, L + 0.79 * R
            g = None
            for x in range(lo_i, hi_i + 1, -1):
                if h[x] < l[x - 2] and h[x] <= z_top and l[x - 2] >= z_bot:
                    g = (h[x], l[x - 2]); break
            if g is None:
                continue
            limit = max(g[0], z_bot)
            out.append((i, i + 1, i + life, i + life + hold, -1, limit, z_top + 0.1 * a, L))
    return out


def fib_fvg(B15, B4, k=2):
    """Dynamic order: the 0.706 limit follows the high made after the ChoCH until filled."""
    h, l, c, o = B15["h"], B15["l"], B15["c"], B15["o"]
    shp, shi, slp, sli = swings(B15, k)
    t15, t4 = B15["t"], B4["t"]
    h4, l4, c4, e4 = B4["h"], B4["l"], B4["c"], B4["ema50"]
    # H4 gaps become active when their third H4 bar has closed
    zones = []                                          # (active_from_time, d, bottom, top, h4_index)
    for x in range(2, B4["n"]):
        if l4[x] > h4[x - 2] and c4[x] > e4[x]:
            zones.append((t4[x] + np.timedelta64(4, "h"), 1, h4[x - 2], l4[x], x))
        if h4[x] < l4[x - 2] and c4[x] < e4[x]:
            zones.append((t4[x] + np.timedelta64(4, "h"), -1, h4[x], l4[x - 2], x))
    rows, busy = [], -1
    zi_start = np.searchsorted(t15, np.array([z[0] for z in zones], dtype="datetime64[ns]"))
    cands = []
    for (zt, d, zb, ztop, x4), i0 in zip(zones, zi_start):
        i_end = min(i0 + 60 * 16, B15["n"] - 2)         # zone lives ~60 H4 bars
        state, ext, ext_i = 0, None, -1
        i = i0
        while i < i_end:
            if state == 0:                              # wait for price to enter the gap
                inside = l[i] <= ztop if d > 0 else h[i] >= zb
                if (d > 0 and c[i] < zb) or (d < 0 and c[i] > ztop):
                    break                               # gap closed through = invalid
                if inside:
                    swept = (np.isfinite(slp[i - 1]) and l[max(i - 20, 0):i + 1].min() < slp[i - 1]) if d > 0 else \
                            (np.isfinite(shp[i - 1]) and h[max(i - 20, 0):i + 1].max() > shp[i - 1])
                    if not swept:
                        break
                    state, ext, ext_i = 1, (l[i] if d > 0 else h[i]), i
            elif state == 1:                            # wait for the change of character
                if d > 0 and l[i] < ext:
                    ext, ext_i = l[i], i
                if d < 0 and h[i] > ext:
                    ext, ext_i = h[i], i
                if (d > 0 and c[i] < zb) or (d < 0 and c[i] > ztop):
                    break
                lvl = shp[i] if d > 0 else slp[i]
                if np.isfinite(lvl) and ((d > 0 and c[i] > lvl) or (d < 0 and c[i] < lvl)):
                    # fib from the sweep extreme to the extreme since; limit at 0.706
                    far = h[ext_i:i + 1].max() if d > 0 else l[ext_i:i + 1].min()
                    fi = fp = None
                    for j in range(i + 1, min(i + 49, B15["n"] - 1)):
                        lim = far - d * 0.706 * abs(far - ext)
                        if d > 0 and l[j] + B15["sp"][j] <= lim:
                            fi, fp = j, min(lim, o[j] + B15["sp"][j]); break
                        if d < 0 and h[j] >= lim:
                            fi, fp = j, max(lim, o[j]); break
                        far = max(far, h[j]) if d > 0 else min(far, l[j])
                    if fi is not None and (fp - ext) * d > 0 and (far - fp) * d > 0:
                        cands.append((fi, i, d, fp, ext, far))
                    break
            i += 1
    for fi, i, d, fp, ext, far in sorted(cands):      # take trades in FILL order
        if fi <= busy:
            continue
        r = evaluate(B15, fi, fi + 96, d, fp, ext, far, i)
        busy = r.pop("exit_i")
        rows.append(r)
    return rows


# ------------------------------------------------------------------ main
def stats(r: np.ndarray):
    r = r[np.isfinite(r)]
    if len(r) < 3 or r.std(ddof=1) == 0:
        return len(r), np.nan, np.nan, np.nan
    return len(r), r.mean(), r.mean() / (r.std(ddof=1) / np.sqrt(len(r))), (r > 0).mean()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tests = [
        ("LIQ_RANGE  (Liquidity Guide: fade range breaks)", [("m15", None), ("h1", None), ("h4", None)], liq_range),
        ("LIQ_SUPPLY (Day Trading Explained: sweep + supply zone)", [("h4", None), ("h1", None)], liq_supply),
        ("PULLBACK   (Pullback system: valid-low break + zone)", [("h4", None), ("h1", None)], pullback),
        ("FIB_GZ     (Top 3 #3: golden zone + FVG)", [("h1", None), ("m15", None)], fib_gz),
        ("PDH_FVG    (Most Profitable: PDH/PDL sweep + BOS + FVG, RR>=2.5)", [("m5", None)], pdh_fvg),
        ("ONE_CANDLE (Top 3 #2: prior daily candle open sweep)", [("m15", "30min")], one_candle),
    ]
    rows = []
    for name, tfs, fn in tests:
        for tf, rs in tfs:
            for m in MARKETS:
                B = load(m, tf, rs)
                if B is None:
                    continue
                for r in run_orders(B, fn(B)):
                    r.update(rule=name, tf=(rs or tf).upper(), market=m)
                    rows.append(r)
            print(f"[r21] {name} {tf} done ({len(rows)} rows)", flush=True)
    name = "FIB_FVG    (Fibonacci Guide: H4 FVG + M15 sweep/ChoCH + 0.706)"
    for m in MARKETS:
        B15 = load(m, "m15")
        B4 = load(m, "m15", "4h")
        if B15 is None:
            continue
        for r in fib_fvg(B15, B4):
            r.update(rule=name, tf="M15", market=m)
            rows.append(r)
    print("[r21] FIB_FVG done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "trades.csv", index=False)

    L = ["ROUND 21 - Trading Lab videos, exact rules (A = video stop/target, B = usual exits:",
         "1.5 ATR stop, 2R target, EMA200 direction). Real spread + swap, stop-first. coin = random side, same geometry.\n"]
    for (rule, tf), g in df.groupby(["rule", "tf"], sort=False):
        L.append(f"== {rule}  [{tf}]")
        for lab, col in (("A video exits", "R"), ("B usual exits", "R_usual")):
            n, mu, t, w = stats(g[col].to_numpy(float))
            gg = g[np.isfinite(g[col])]
            mp = gg.groupby("market")[col].mean()
            if n < 3:
                L.append(f"   {lab}: {n} trades")
                continue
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
