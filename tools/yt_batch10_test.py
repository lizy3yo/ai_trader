"""YouTube hunt batch 10 (2026-11-26). Plan: results/yt_hunt/batch10_PLAN.md (written before testing).

  python tools/yt_batch10_test.py    -> results/yt_hunt/batch10_results.txt + batch10_results.json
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
import tools.yt_batch2_test as B2         # noqa: E402
import tools.yt_batch3_test as B3         # noqa: E402
import tools.yt_batch5_robust as B5R      # noqa: E402
import tools.yt_batch6_test as B6         # noqa: E402

R23.TFMIN.setdefault("m1", 1)
OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def prev(x, k=1):
    return np.r_[np.full(k, np.nan), x[:-k]]


def rows_for(markets, tf, fn):
    out = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        for r in fn(B):
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


# ------------------------------------------------------------------ 1 Larry Williams volatility breakout
def lw_breakout(B, k=0.5, sp_mult=1.0, side=0):
    o, h, l, c, n = B["o"], B["h"], B["l"], B["c"], B["n"]
    sp = B["sp"] * sp_mult
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    day = t.normalize()
    rth = (mins >= 570) & (mins < 960)
    df = pd.DataFrame({"d": day, "i": np.arange(n), "h": h, "l": l, "o": o})[rth]
    g = df.groupby("d").agg(s=("i", "first"), e=("i", "last"), hi=("h", "max"), lo=("l", "min"), op=("o", "first"))
    g = g[(g.e - g.s) * B["tf"] >= 300]                      # full sessions only
    rows = []
    Bx = dict(B, sp=sp)
    for j in range(1, len(g)):
        y, d0 = g.iloc[j - 1], g.iloc[j]
        if (d0.name - y.name).days > 4:
            continue
        rng = y.hi - y.lo
        up, dn = d0.op + k * rng, d0.op - k * rng
        s, e = int(d0.s), int(d0.e)
        for i in range(s, e + 1):
            hu = (h[i] + sp[i] >= up) and side >= 0
            hd = (l[i] <= dn) and side <= 0
            if not (hu or hd):
                continue
            if hu and hd:                                     # both in one bar: count as stopped
                d = 1 if side >= 0 else -1
                R = -1.0 - sp[i] / max(up - dn, 1e-12)
                rows.append({"ny": pd.Timestamp(B["t"][i]), "dir": d, "R": R, "coin": -1.0})
                break
            d = 1 if hu else -1
            fp = max(up, o[i] + sp[i]) if d > 0 else min(dn, o[i])
            st = dn if d > 0 else up + sp[i]
            if (fp - st) * d <= 0:
                break
            R, ex = L.walk_custom(Bx, i, d, fp, st, None, [], False, e)
            if np.isfinite(R):
                rows.append({"ny": pd.Timestamp(B["t"][i]), "dir": d, "R": R, "coin": L.coin_matched(Bx, i, ex, abs(fp - st))})
            break
    return rows


# ------------------------------------------------------------------ 2 Keltner breakout + ATR trail
def keltner(B, shorts=False):
    c, h, l = B["c"], B["h"], B["l"]
    mid = L.ema(c, 20)
    a10, a14 = L.tv_atr(B, 10), L.tv_atr(B, 14)
    ub, lb = mid + 2 * a10, mid - 2 * a10
    sig = []
    for i in range(30, B["n"] - 1):
        if c[i] > ub[i] and c[i - 1] <= ub[i - 1]:
            sig.append((i, 1, (lambda fp, x=a14[i]: fp - 2 * x), [], {}))
        elif shorts and c[i] < lb[i] and c[i - 1] >= lb[i - 1]:
            sig.append((i, -1, (lambda fp, x=a14[i]: fp + 2 * x), [], {}))
    return sig, a14, None


def keltner_rows(B, shorts=False):
    """Walk each trade with a 2 ATR trail from the highest high (lowest low) since entry, exit on a close beyond it."""
    sig, a14, _ = keltner(B, shorts)
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    rows, busy = [], -1
    for i, d, stf, _, _ in sig:
        fi = i + 1
        if fi <= busy or fi >= n:
            continue
        fp = o[fi] + (sp[fi] if d > 0 else 0)
        st0 = stf(fp)
        risk = abs(fp - st0)
        ext = h[fi] if d > 0 else l[fi]
        ex_sig = np.zeros(n, bool)
        k = fi
        while k < n - 1:
            ext = max(ext, h[k]) if d > 0 else min(ext, l[k])
            trail = ext - d * 2 * a14[k]
            if (c[k] - trail) * d < 0:
                ex_sig[k] = True
                break
            k += 1
        R, ex = L.walk_custom(B, fi, d, fp, fp - d * 50 * risk, ex_sig, [], False, min(k + 1, n - 1))
        R = R * 50                                            # back to units of the initial 2 ATR risk
        rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "coin": 50 * L.coin_matched(B, fi, ex, 50 * risk)})
        busy = ex
    return rows


# ------------------------------------------------------------------ 3 inside bar + wick filter (H1 replay)
def inside_bar(m, tgt=1.0):
    Bd, H = B5R.daily_from_h1(m)
    o, h, l, c = Bd["o"], Bd["h"], Bd["l"], Bd["c"]
    ho, hh, hl, hsp = H["o"], H["h"], H["l"], H["sp"]
    HB = R23.load(m, "h1")
    rows, busy = [], -1
    for i in range(2, Bd["n"]):
        c1, c2 = i - 1, i - 2
        if not (h[c2] > h[c1] and l[c2] < l[c1] and abs(c[c1] - o[c1]) < 0.5 * (h[c1] - l[c1])):
            continue
        up, dn = h[c1], l[c1]
        for k in range(Bd["s"][i], Bd["e"][i] + 1):
            if k <= busy:
                break
            hu, hd = hh[k] + hsp[k] >= up, hl[k] <= dn
            if not (hu or hd):
                continue
            if hu and hd:
                rows.append({"ny": pd.Timestamp(HB["t"][k]), "dir": 1, "R": -1.0, "coin": -1.0})
                busy = k
                break
            d = 1 if hu else -1
            fp = max(up, ho[k] + hsp[k]) if d > 0 else min(dn, ho[k])
            st = dn if d > 0 else up + hsp[k]
            risk = abs(fp - st)
            if risk <= 0:
                break
            R, ex = L.walk_custom(HB, k, d, fp, st, None, [(fp + d * tgt * risk, 1.0)])
            if np.isfinite(R):
                rows.append({"ny": pd.Timestamp(HB["t"][k]), "dir": d, "R": R, "coin": L.coin_matched(HB, k, ex, risk)})
            busy = ex
            break
    return rows


# ------------------------------------------------------------------ 4 Heikin Ashi + MFI
def ha_mfi(B):
    o, h, l, c, v, a = B["o"], B["h"], B["l"], B["c"], B["v"], B["atr"]
    hc = (o + h + l + c) / 4
    ho = np.empty_like(c)
    ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    green = hc > ho
    tp = (h + l + c) / 3
    mf = tp * v
    pos = pd.Series(np.where(tp > prev(tp), mf, 0.0)).rolling(14).sum()
    neg = pd.Series(np.where(tp < prev(tp), mf, 0.0)).rolling(14).sum()
    mfi = (100 - 100 / (1 + pos / neg.replace(0, np.nan))).to_numpy()
    e200 = B["ema200"]
    sig = []
    for i in range(210, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        if c[i] > e200[i] and mfi[i] < 20 and green[i] and not green[i - 1]:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 5 * x), [(0.25, 1.0)], {"in_R": True}))
        elif c[i] < e200[i] and mfi[i] > 80 and not green[i] and green[i - 1]:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + 5 * x), [(0.25, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 5 RSI + ADX momentum
def rsi_adx(B):
    c = B["c"]
    r = R23.rsi(c, 14)
    _, _, adx = B3.dmi(B, 14)
    e21 = L.ema(c, 21)
    e200 = B["ema200"]
    sig = []
    for i in range(210, B["n"] - 1):
        if r[i] > 70 and r[i - 1] <= 70 and c[i] > e200[i] and adx[i] > 25 and c[i] > e21[i]:
            sig.append((i, 1, e21[i], [(1.5, 1.0)], {"in_R": True}))
        elif r[i] < 30 and r[i - 1] >= 30 and c[i] < e200[i] and adx[i] > 25 and c[i] < e21[i]:
            sig.append((i, -1, e21[i], [(1.5, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 6 Parabolic SAR + Alligator
def alligator(B):
    hl2 = (B["h"] + B["l"]) / 2
    return prev(L.rma(hl2, 13), 8), prev(L.rma(hl2, 8), 5), prev(L.rma(hl2, 5), 3)


def psar_alligator(B):
    h, l, c = B["h"], B["l"], B["c"]
    sar, tr = B2.psar(h, l)
    jaw, teeth, lips = alligator(B)
    s200 = L.sma(c, 200)
    sig = []
    for i in range(210, B["n"] - 1):
        if tr[i] == 1 and tr[i - 1] == -1 and lips[i] > teeth[i] > jaw[i] and c[i] > s200[i] and l[i] > jaw[i] and l[i] > s200[i]:
            sig.append((i, 1, sar[i], [(1.5, 1.0)], {"in_R": True}))
        elif tr[i] == -1 and tr[i - 1] == 1 and lips[i] < teeth[i] < jaw[i] and c[i] < s200[i] and h[i] < jaw[i] and h[i] < s200[i]:
            sig.append((i, -1, sar[i], [(1.5, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 7 bullish engulfing, next day
def engulf_next(B):
    o, c, a = B["o"], B["c"], B["atr"]
    s200 = L.sma(c, 200)
    sig = []
    for i in range(205, B["n"] - 1):
        if c[i - 1] < o[i - 1] and c[i] > o[i] and o[i] <= c[i - 1] and c[i] > o[i - 1] and c[i] > s200[i] and np.isfinite(a[i]):
            sig.append((i, 1, (lambda fp, x=a[i]: fp - B6.NOSTOP * x), [], {}))
    return sig


def engulf_etf(t):
    d = B1.etf(t)
    o, c = d.AOpen.to_numpy(), d.AClose.to_numpy()
    s200 = pd.Series(c).rolling(200).mean().to_numpy()
    sig = (np.r_[False, (c[:-1] < o[:-1])]) & (c > o) & (o <= np.r_[np.nan, c[:-1]]) & (c > np.r_[np.nan, o[:-1]]) & (c > s200)
    r = np.r_[c[1:] / o[1:] - 1, np.nan]                          # next day open -> close
    base = r[np.isfinite(r)]
    rr = r[sig & np.isfinite(r)] - 0.001
    return rr, base


# ------------------------------------------------------------------ 8 stochastic 55 at support
def stoch55(B, use_level=True):
    h, l, c, a = B["h"], B["l"], B["c"], B["atr"]
    hh = pd.Series(h).rolling(55).max().to_numpy()
    ll = pd.Series(l).rolling(55).min().to_numpy()
    raw = 100 * (c - ll) / np.where(hh > ll, hh - ll, np.nan)
    K = pd.Series(raw).rolling(3).mean().to_numpy()
    D = pd.Series(K).rolling(3).mean().to_numpy()
    lo50 = pd.Series(l).rolling(50).min().shift(5).to_numpy()
    hi50 = pd.Series(h).rolling(50).max().shift(5).to_numpy()
    sig = []
    for i in range(70, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        if K[i] > D[i] and K[i - 1] <= D[i - 1] and K[i] < 20 and np.nanmin(K[i - 4:i + 1]) <= 15:
            dip = l[i - 4:i + 1].min()
            if not use_level or abs(dip - lo50[i]) <= 0.5 * a[i]:
                sig.append((i, 1, l[i - 9:i + 1].min() - 2 * a[i], [(1.5, 1.0)], {"in_R": True}))
        elif K[i] < D[i] and K[i - 1] >= D[i - 1] and K[i] > 80 and np.nanmax(K[i - 4:i + 1]) >= 85:
            top = h[i - 4:i + 1].max()
            if not use_level or abs(top - hi50[i]) <= 0.5 * a[i]:
                sig.append((i, -1, h[i - 9:i + 1].max() + 2 * a[i], [(1.5, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 9 Alligator + engulfing scalp
def alli_engulf(B):
    o, h, l, c, a = B["o"], B["h"], B["l"], B["c"], B["atr"]
    jaw, teeth, lips = alligator(B)
    top, bot = np.fmax(np.fmax(jaw, teeth), lips), np.fmin(np.fmin(jaw, teeth), lips)
    bull = (c > o) & (prev(c) < prev(o)) & (c >= prev(o)) & (o <= prev(c))
    bear = (c < o) & (prev(c) > prev(o)) & (c <= prev(o)) & (o >= prev(c))
    sig = []
    for i in range(30, B["n"] - 1):
        if not np.isfinite(a[i]) or not np.isfinite(top[i]):
            continue
        if bull[i] and l[i] > top[i]:
            sig.append((i, 1, bot[i] - 0.1 * a[i], [(1.0, 1.0)], {"in_R": True}))
        elif bear[i] and h[i] < bot[i]:
            sig.append((i, -1, top[i] + 0.1 * a[i], [(1.0, 1.0)], {"in_R": True}))
    return sig


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 10 - results (plan: results/yt_hunt/batch10_PLAN.md)\n")
    say("== 1 Larry Williams volatility breakout: open +- 0.5 x yesterday's range, stop = other level, out by 16:00 (TestedNQ)")
    for m in ("US100Cash", "US500Cash"):
        for tf in ("m5", "m15"):
            B1.summarize(f"0y8yBvqJyXU_{m}_{tf}", rows_for([m], tf, lw_breakout), f"{m} {tf.upper()} k 0.5")
    B1.summarize("0y8yBvqJyXU_m15", rows_for(MK, "m15", lw_breakout), "11 markets M15 k 0.5")
    for k in (0.4, 0.6, 0.7):
        B1.summarize(f"0y8yBvqJyXU_k{k}", rows_for(["US100Cash"], "m15", lambda B, k=k: lw_breakout(B, k)), f"US100 M15 k {k}")
    B1.summarize("0y8yBvqJyXU_sp2", rows_for(["US100Cash"], "m15", lambda B: lw_breakout(B, 0.5, 2.0)), "US100 M15 spread x2")
    B1.summarize("0y8yBvqJyXU_long", rows_for(["US100Cash"], "m15", lambda B: lw_breakout(B, 0.5, 1.0, 1)), "US100 M15 longs only")
    B1.summarize("0y8yBvqJyXU_short", rows_for(["US100Cash"], "m15", lambda B: lw_breakout(B, 0.5, 1.0, -1)), "US100 M15 shorts only")
    x = pd.DataFrame(rows_for(["US100Cash"], "m15", lw_breakout))
    if len(x):
        say("      US100 M15 by year: " + ", ".join(f"{y} {g.R.sum():+.1f}R ({len(g)})" for y, g in x.groupby(x.ny.dt.year)))

    say("\n== 2 Keltner (EMA20 +- 2 ATR10) close breakout, 2 ATR trailing stop, daily (BacktestedHub)")
    B1.summarize("TBhv2tofPI8", rows_for(MK, "d1", keltner_rows), "11 markets D1 longs (R per initial 2 ATR)")
    B1.summarize("TBhv2tofPI8_ls", rows_for(MK, "d1", lambda B: keltner_rows(B, True)), "11 markets D1 long + short")

    say("\n== 3 Inside bar with a big-wick inside candle, stop orders at its high/low, H1 replay (Profectus AI)")
    for tg in (1.0, 5.0):
        rows = []
        for m in MK:
            for r in inside_bar(m, tg):
                r.update(market=m, tf="D1")
                rows.append(r)
        B1.summarize(f"Ug3TYTSqaM4_{tg:g}", rows, f"11 markets daily, target {tg:g}R")

    say("\n== 4 Heikin Ashi first green + MFI < 20 above EMA200, 5 ATR stop, 0.25R target (Trader's Landing)")
    B1.summarize("Ga77R3jFL4E_eur", B6.run(["EURUSD"], "h4", ha_mfi), "EURUSD H4 (video)")
    B1.summarize("Ga77R3jFL4E", B6.run(MK, "h4", ha_mfi), "11 markets H4")

    say("\n== 5 RSI crosses 70 / 30 + ADX > 25 + EMA200, stop at EMA21, 1.5R (TRADING RUSH)")
    for tf in ("h1", "m15"):
        B1.summarize(f"uSkGE0ujyn4_{tf}", B6.run(MK, tf, rsi_adx), f"11 markets {tf.upper()}")

    say("\n== 6 Parabolic SAR flip + Alligator aligned + SMA200, stop at SAR, 1.5R (TRADING RUSH)")
    B1.summarize("WxpYH4CmQ1U_gold", B6.run(["GOLD"], "m30", psar_alligator), "GOLD M30 (video)")
    B1.summarize("WxpYH4CmQ1U", B6.run(MK, "m30", psar_alligator), "11 markets M30")

    say("\n== 7 Bullish engulfing above SMA200: buy next open, sell next close (TRADING RUSH)")
    B1.summarize("CHZjILOv_Mo", [dict(r, R=r["R"] * B6.NOSTOP, coin=r["coin"] * B6.NOSTOP) for r in _engulf_rows()],
                 "11 markets D1 (ATR units)")
    for t in ("SPY", "QQQ"):
        rr, base = engulf_etf(t)
        n_, mu, tt = tstat(rr)
        say(f"   {t}: {n_} signals, next-day open->close avg {100 * mu:+.3f}% (after 0.1% cost), up {100 * (rr > 0).mean():.0f}%, t {tt:+.1f} | all days {100 * base.mean():+.3f}%")

    say("\n== 8 Stochastic 55 oversold/overbought cross at a 50-bar low/high, stop 10-bar extreme +- 2 ATR, 1.5R (Asia Forex Mentor)")
    for tf in ("d1", "h4"):
        B1.summarize(f"HxlmHHwKB8w_fx_{tf}", B6.run(B1.FX, tf, stoch55), f"7 FX {tf.upper()} at level")
        B1.summarize(f"HxlmHHwKB8w_{tf}", B6.run(MK, tf, stoch55), f"11 markets {tf.upper()} at level")
        B1.summarize(f"HxlmHHwKB8w_nolvl_{tf}", B6.run(MK, tf, lambda B: stoch55(B, False)), f"11 markets {tf.upper()} no level filter")

    say("\n== 9 Alligator: candle clear of all three lines + engulfing, stop beyond the lines, 1R (Forex Trading Lions)")
    for tf in ("m5", "m1"):
        B1.summarize(f"dQh-WXMI0SE_eur_{tf}", B6.run(["EURUSD"], tf, alli_engulf), f"EURUSD {tf.upper()} (video)")
    B1.summarize("dQh-WXMI0SE", B6.run(MK, "m5", alli_engulf), "11 markets M5")
    (OUT / "batch10_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch10_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


def _engulf_rows():
    out = []
    for m in MK:
        B = R23.load(m, "d1")
        for r in L.run_market(B, engulf_next(B), None, max_hold=0):
            r.update(market=m, tf="D1")
            out.append(r)
    return out


if __name__ == "__main__":
    main()
