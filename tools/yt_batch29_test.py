"""YouTube hunt batch 29 (2026-11-27). Plan: results/yt_hunt/batch29_PLAN.md (written before testing).

  python tools/yt_batch29_test.py [A] [B] [C]   -> results/yt_hunt/batch29_results.txt + batch29_results.json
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

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def atr14(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    return pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()


def weekly_tide(t, c):
    """+1 / -1 / 0 per day: slope of the weekly MACD(12,26,9) histogram of the last COMPLETED week before this day's week."""
    t = pd.DatetimeIndex(t)
    wk = t.to_period("W")
    wc = pd.Series(c, index=wk).groupby(level=0).last()
    m = ema(wc.to_numpy(), 12) - ema(wc.to_numpy(), 26)
    hist = m - ema(m, 9)
    sl = np.sign(np.r_[np.nan, np.diff(hist)])
    sl[:35] = 0                                       # warm-up
    prev = pd.Series(np.r_[0, sl[:-1]], index=wc.index)   # value known during week w = slope of week w-1
    return prev.reindex(wk).fillna(0).to_numpy()


def force2(c, v, n=2):
    fi = np.r_[0.0, np.diff(c)] * v
    return ema(fi, n)


# ------------------------------------------------------------------ A: Triple Screen on ETFs (long only)
def ts_etf_trades(d, book=False, mask=None):
    o, h, l, c, v = (d[k].to_numpy() for k in ("AOpen", "AHigh", "ALow", "AClose", "Volume"))
    t = d.index
    tide = weekly_tide(t, c)
    f2 = force2(c, v.astype(float))
    a = atr14(h, l, c)
    n = len(c)
    if mask is None:
        if book:
            setup = (tide > 0) & (f2 < 0)
        else:
            setup = (tide > 0) & (np.r_[np.nan, f2[:-1]] < 0) & (f2 > np.r_[np.nan, f2[:-1]])
    else:
        setup = mask
    out, i = [], 40
    while i < n - 1:
        if not (setup[i] and np.isfinite(a[i])):
            i += 1
            continue
        k = i + 1
        lvl = h[i] * 1.0001                           # one tick above the high
        if h[k] < lvl:
            i += 1
            continue
        fp = max(lvl, o[k])
        risk = 2 * a[i]
        st = fp - risk
        j = k
        ex = None
        while j < n:
            if j > k and l[j] <= st:
                ex = min(st, o[j])
                break
            if j == k and l[j] <= st:                # same-day stop after the fill
                ex = st
                break
            st = max(st, c[j] - 2 * a[j])
            j += 1
        if ex is None:
            ex, j = c[-1], n - 1
        ret = ex * 0.9995 / (fp * 1.0005) - 1
        out.append((t[k], t[j], ret, ret * fp / risk))
        i = j + 1
    return out


def ts_etf(tk, key):
    d = B1.etf(tk)
    for book in (False, True):
        lab = "A2 book (FI2 < 0)" if book else "A1 video (FI2 dips below 0 and turns up)"
        tr = ts_etf_trades(d, book)
        R = np.array([x[3] for x in tr])
        k, mu, tt = tstat(R)
        # equity: invested only in trades; compare with holding
        eq = np.prod([1 + x[2] for x in tr])
        yrs = (d.index[-1] - d.index[40]).days / 365.25
        cagr = eq ** (1 / yrs) - 1
        hold = (d.AClose.iloc[-1] / d.AClose.iloc[40]) ** (1 / yrs) - 1
        inv = sum((x[1] - x[0]).days for x in tr) / ((d.index[-1] - d.index[40]).days)
        # random long entries, same exit mechanics
        rng = np.random.default_rng(29)
        p = len(tr) / len(d)
        rand = []
        for _ in range(300):
            rr = [x[3] for x in ts_etf_trades(d, mask=rng.random(len(d)) < p * 1.0)]
            rand.append(np.mean(rr) if rr else np.nan)
        rand = np.array(rand)
        beat = 100 * np.nanmean(mu > rand)
        ok = tt >= 3 and mu > np.nanpercentile(rand, 95)
        s = pd.Series([x[3] for x in tr], index=[x[0] for x in tr]).sort_index().to_numpy()
        h1, h2 = s[:len(s) // 2].mean(), s[len(s) // 2:].mean()
        say(f"   {tk} {lab}: {k} trades, win {100 * np.mean(R > 0):.0f}%, avg {mu:+.3f}R, t {tt:+.1f}, halves {h1:+.3f}/{h2:+.3f}, "
            f"beats {beat:.0f}% of random entries (random avg {np.nanmean(rand):+.3f}R) | {100 * cagr:.1f}%/yr invested {100 * inv:.0f}% "
            f"of the time vs hold {100 * hold:.1f}%/yr -> {'PASS' if ok else 'fail'}")
        B1.RES[f"{key}_{'A2' if book else 'A1'}"] = {"trades": int(k), "avgR": round(float(mu), 3), "t": round(float(tt), 2),
                                                     "beat_random": round(float(beat), 1), "cagr": round(100 * cagr, 2),
                                                     "hold": round(100 * hold, 2), "pass": bool(ok)}


def ts_rows(B, book=False):
    o, h, l, c, v, sp, n = B["o"], B["h"], B["l"], B["c"], B["v"].astype(float), B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    tide = weekly_tide(t, c)
    f2 = force2(c, v)
    a = B["atr"]
    p2 = np.r_[np.nan, f2[:-1]]
    if book:
        lo_set, sh_set = (tide > 0) & (f2 < 0), (tide < 0) & (f2 > 0)
    else:
        lo_set = (tide > 0) & (p2 < 0) & (f2 > p2)
        sh_set = (tide < 0) & (p2 > 0) & (f2 < p2)
    trl_l, trl_s = c - 2 * a, c + 2 * a
    rows, busy = [], -1
    for i in range(40, n - 1):
        if i <= busy or not np.isfinite(a[i]):
            continue
        k = i + 1
        if lo_set[i] and h[k] + sp[k] >= h[i]:
            d, fp = 1, max(h[i], o[k] + sp[k])
        elif sh_set[i] and l[k] <= l[i]:
            d, fp = -1, min(l[i], o[k])
        else:
            continue
        risk = 2 * a[i]
        stop = fp - d * risk
        R, ex = L.walk_custom(B, k, d, fp, stop, None, (), False, n - 1, trl_l if d > 0 else trl_s)
        if np.isfinite(R):
            rows.append({"ny": t[k], "dir": d, "R": R, "market": B["m"], "tf": "D1", "coin": L.coin_matched(B, k, ex, risk)})
            busy = ex
    return rows


def part_a():
    say("A. Elder Triple Screen (0zojFghDnsw / Z6DBjN9_CVs)")
    ts_etf("SPY", "0zojFghDnsw_SPY")
    ts_etf("XLK", "Z6DBjN9_CVs_XLK")
    for book in (False, True):
        rows = []
        for m in MK:
            rows += ts_rows(R23.load(m, "d1"), book)
        B1.summarize(f"0zojFghDnsw_11_{'A2' if book else 'A1'}", rows, f"11 markets D1 {'A2 book' if book else 'A1 video'}")


# ------------------------------------------------------------------ B: Force Index pullback, 4h trend / 1h entry
def fi_rows(B):
    o, h, l, c, v, sp, n = B["o"], B["h"], B["l"], B["c"], B["v"].astype(float), B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    s = pd.Series(c, index=t)
    c4 = s.resample("4h").last().dropna()
    e4 = pd.Series(ema(c4.to_numpy(), 20), index=c4.index)
    dif = np.sign(e4.diff())
    up5 = (dif.rolling(5).sum() == 5)
    dn5 = (dif.rolling(5).sum() == -5)
    # a 4h bar labelled T covers [T, T+4h); it is complete once an H1 bar opens at >= T+4h
    def to_h1(x):
        x = x.copy()
        x.index = x.index + pd.Timedelta(hours=4)
        return x.reindex(t, method="ffill").to_numpy()
    tu, td = to_h1(up5.astype(float)) > 0, to_h1(dn5.astype(float)) > 0
    turn_dn, turn_up = to_h1((dif < 0).astype(float)) > 0, to_h1((dif > 0).astype(float)) > 0
    f5 = force2(c, v, 5)
    ll10 = pd.Series(l).rolling(10).min().to_numpy()
    hh10 = pd.Series(h).rolling(10).max().to_numpy()
    dow = t.dayofweek.to_numpy()
    nxt_day = np.r_[t.normalize()[1:] != t.normalize()[:-1], True]
    fri_last = (dow == 4) & nxt_day | ((dow == 4) & np.r_[dow[1:] != 4, True])
    rows, busy = [], -1
    for i in range(200, n - 1):
        if i <= busy:
            continue
        k = i + 1
        if dow[k] == 0 or dow[i] == 0:
            continue
        if tu[i] and f5[i] < 0 and h[k] + sp[k] >= h[i]:
            d, fp, stop = 1, max(h[i], o[k] + sp[k]), ll10[i]
            ex_sig = turn_dn | fri_last
        elif td[i] and f5[i] > 0 and l[k] <= l[i]:
            d, fp, stop = -1, min(l[i], o[k]), hh10[i] + sp[k]
            ex_sig = turn_up | fri_last
        else:
            continue
        risk = abs(fp - stop)
        if not np.isfinite(risk) or risk <= 0 or (fp - stop) * d <= 0:
            continue
        # Friday close: exit at the close of the last Friday bar = next bar's open (Monday) is wrong; use the bar's close
        fr = np.flatnonzero(fri_last[k:])
        end = k + fr[0] if len(fr) else n - 1
        R, ex = L.walk_custom(B, k, d, fp, stop, turn_dn if d > 0 else turn_up, (), False, end)
        if ex == end and fri_last[end] and np.isfinite(R):
            pass
        if np.isfinite(R):
            rows.append({"ny": t[k], "dir": d, "R": R, "market": B["m"], "tf": "H1", "coin": L.coin_matched(B, k, ex, risk)})
            busy = ex
    return rows


def part_b():
    say("B. Elder Force Index pullback, 4h trend / 1h entry (SeW6cWJ_m4A)")
    B1.summarize("SeW6cWJ_m4A_USDJPY", fi_rows(R23.load("USDJPY", "h1")), "USDJPY H1 (video)")
    rows = []
    for m in MK:
        rows += fi_rows(R23.load(m, "h1"))
    B1.summarize("SeW6cWJ_m4A_11", rows, "11 markets H1")


# ------------------------------------------------------------------ C: COT rules (CFTC history, yfinance futures)
COM = {"088691": "GC", "084691": "SI", "085692": "HG", "076651": "PL", "075651": "PA", "067651": "CL", "023651": "NG",
       "022651": "HO", "111659": "RB", "002602": "ZC", "005602": "ZS", "001602": "ZW", "007601": "ZL", "026603": "ZM",
       "083731": "KC", "080732": "SB", "073732": "CC", "033661": "CT", "057642": "LE", "054642": "HE"}
LEG = {"13874A": "ES", "088691": "GC", "067651": "CL", "099741": "6E", "043602": "ZN"}
COST = 0.0005


def fut(tk):
    d = pd.read_csv(ROOT / f"data/cot/prices/{tk}.csv", parse_dates=["Date"]).set_index("Date").Close
    return d[d > 0]


def weekly_frame(cot, code, tk, cols):
    """One row per report, on its Friday release: signal price and the following Friday closes."""
    x = cot[cot.code == code].set_index("date")[cols].sort_index()
    wk = fut(tk).resample("W-FRI").last().dropna()
    x.index = x.index + pd.Timedelta(days=3)                     # Tuesday report -> Friday release
    x = x[~x.index.duplicated()]
    x = x.reindex(wk.index, method="ffill", limit=1).dropna()
    x["px"] = wk.reindex(x.index)
    for h in (1, 4):
        x[f"f{h}"] = wk.shift(-h).reindex(x.index) / x.px - 1
    return x.dropna(subset=["px"])


def c1(cot, win=26):
    allw, per = [], {}
    for code, tk in COM.items():
        x = weekly_frame(cot, code, tk, ["mm_net"])
        ch = np.sign(x.mm_net.diff())
        corr = x.px.rolling(win).corr(x.mm_net)
        ok = (corr >= 0.5) & (ch != 0) & x.f1.notna()
        r = (ch * x.f1 - 2 * COST)[ok]
        per[tk] = r.mean()
        allw.append(r.rename(tk))
    W = pd.concat(allw, axis=1)
    wk = W.mean(axis=1).dropna()
    n, mu, tt = tstat(wk)
    h1, h2 = wk.iloc[:len(wk) // 2].mean(), wk.iloc[len(wk) // 2:].mean()
    pos = sum(v > 0 for v in per.values())
    ntr = int(W.notna().sum().sum())
    ok = tt >= 3 and pos > len(per) / 2 and h1 > 0 and h2 > 0
    say(f"   C1 window {win}w: {ntr} trades in {n} weeks, avg {100 * W.stack().mean():+.3f}%/trade, weekly avg {100 * mu:+.3f}%, "
        f"t {tt:+.1f}, markets + {pos}/{len(per)}, halves {100 * h1:+.3f}/{100 * h2:+.3f}% (coin = -0.100%) -> {'PASS' if ok else 'fail'}")
    B1.RES[f"RWNf7VSJndY_C1_{win}"] = {"trades": ntr, "weeks": int(n), "weekly_avg_pct": round(100 * mu, 3),
                                        "t": round(float(tt), 2), "mkts": f"{pos}/{len(per)}", "pass": bool(ok)}


def nonoverlap(sig, hold):
    idx, last = [], -10 ** 9
    for i in np.flatnonzero(sig):
        if i >= last + hold:
            idx.append(i)
            last = i
    return np.array(idx, int)


def random_test(frames, counts, fn_ret, hold, draws=300, seed=29):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(draws):
        rr = []
        for key, x in frames.items():
            m = len(x)
            for side, k in counts[key].items():
                if k == 0 or m <= hold:
                    continue
                pick = rng.choice(m - hold, size=min(k, m - hold), replace=False)
                rr += list(fn_ret(x, pick, side))
        out.append(np.nanmean(rr) if rr else np.nan)
    return np.array(out)


def c2(leg):
    frames, counts, trades, per = {}, {}, [], {}

    def ret(x, ii, side):
        return side * x.f4.to_numpy()[ii] - 2 * COST
    for code, tk in LEG.items():
        x = weekly_frame(leg, code, tk, ["nc_net"]).dropna(subset=["f4"])
        v = x.nc_net.to_numpy()
        rank = np.full(len(v), np.nan)
        for i in range(156, len(v)):
            rank[i] = (v[i - 156:i] < v[i]).mean()
        lo = nonoverlap(rank <= 0.10, 4)
        hi = nonoverlap(rank >= 0.90, 4)
        frames[tk] = x.iloc[156:].reset_index(drop=True)
        counts[tk] = {1: len(lo), -1: len(hi)}
        trades += list(np.r_[ret(x, lo, 1), ret(x, hi, -1)])
        per[tk] = (np.nanmean(x.f4.to_numpy()[lo]), np.nanmean(x.f4.to_numpy()[hi]), len(lo), len(hi))
    n, mu, tt = tstat(trades)
    rand = random_test(frames, counts, ret, 4)
    beat = 100 * np.nanmean(mu > rand)
    ok = tt >= 3 and mu > np.nanpercentile(rand, 95)
    say(f"   C2 crowding fade, 4-week hold: {n} trades, win {100 * np.mean(np.array(trades) > 0):.0f}%, avg {100 * mu:+.3f}%/trade, "
        f"t {tt:+.1f}, beats {beat:.0f}% of random week sets (random avg {100 * np.nanmean(rand):+.3f}%) -> {'PASS' if ok else 'fail'}")
    for k, (a, b, c, d) in per.items():
        say(f"     {k}: 4 weeks after crowded short {100 * a:+.2f}% (n {c}), after crowded long {100 * b:+.2f}% (n {d})")
    B1.RES["UQKtdkwYJYA_C2"] = {"trades": int(n), "avg_pct": round(100 * mu, 3), "t": round(float(tt), 2),
                                "beat_random": round(float(beat), 1), "pass": bool(ok)}


def c3(cot, codes, win, label, key):
    res = {}
    for zone, hold_days in (("0..+2", 30), ("0..+2", 45), ("< -3", 14), ("< -3", 7)):
        frames, counts, trades = {}, {}, []
        hold_w = max(1, hold_days // 7)
        for code in codes:
            tk = COM[code]
            x = cot[cot.code == code].set_index("date")[["comm_net", "mm_net"]].sort_index()

            def z(s):
                return (s - s.rolling(win).mean()) / s.rolling(win).std()
            nz = (z(x.comm_net) - z(x.mm_net)).dropna()
            nz.index = nz.index + pd.Timedelta(days=3)
            px = fut(tk)
            ent = px.index.searchsorted(nz.index)                   # Friday release close (or next trading day)
            keep = ent < len(px)
            ent, val = ent[keep], nz.to_numpy()[keep]
            ext = px.index.searchsorted(px.index[ent] + pd.Timedelta(days=hold_days))
            ok2 = ext < len(px)
            ent, ext, val = ent[ok2], ext[ok2], val[ok2]
            r_all = px.to_numpy()[ext] / px.to_numpy()[ent] - 1 - 2 * COST
            sig = ((val >= 0) & (val <= 2)) if zone == "0..+2" else (val < -3)
            ii = nonoverlap(sig, hold_w)
            frames[tk] = pd.DataFrame({"r": r_all})
            counts[tk] = {1: len(ii)}
            trades += list(r_all[ii])

        def ret(x, ii, side):
            return x.r.to_numpy()[ii]
        n, mu, tt = tstat(trades)
        if n < 3:
            say(f"   C3 {label} net Z {zone}, hold {hold_days} days: {n} trades")
            continue
        rand = random_test(frames, counts, ret, hold_w)
        beat = 100 * np.nanmean(mu > rand)
        ok = tt >= 3 and mu > np.nanpercentile(rand, 95)
        say(f"   C3 {label} net Z {zone}, hold {hold_days} days: {n} trades, win {100 * np.mean(np.array(trades) > 0):.0f}%, "
            f"avg {100 * mu:+.2f}%, t {tt:+.1f}, beats {beat:.0f}% of random entries (random avg {100 * np.nanmean(rand):+.2f}%)"
            f" -> {'PASS' if ok else 'fail'}")
        res[f"{zone} {hold_days}d"] = {"trades": int(n), "avg_pct": round(100 * mu, 2), "t": round(float(tt), 2),
                                       "beat_random": round(float(beat), 1), "pass": bool(ok)}
    B1.RES[key] = res


def part_c():
    say("C. COT rules (CFTC history 1986/2006-2026, yfinance continuous futures, 0.05% per side)")
    cot = pd.read_csv(ROOT / "data/cot/disagg.csv", parse_dates=["date"], dtype={"code": str})
    leg = pd.read_csv(ROOT / "data/cot/legacy.csv", parse_dates=["date"], dtype={"code": str})
    say(" C1 managed-money change trend-follow, 20 commodities (RWNf7VSJndY)")
    for w in (26, 13, 52):
        c1(cot, w)
    say(" C2 speculator crowding fade, S&P / gold / crude / euro / 10y note (UQKtdkwYJYA)")
    c2(leg)
    say(" C3 net z-score, commercials minus managed money (Sk5ymMnx38Q)")
    c3(cot, ["085692"], 156, "copper 156w", "Sk5ymMnx38Q_C3_copper")
    c3(cot, ["085692"], 52, "copper 52w", "Sk5ymMnx38Q_C3_copper52")
    c3(cot, list(COM), 156, "20 commodities 156w", "Sk5ymMnx38Q_C3_20")


def main():
    parts = [p.upper() for p in sys.argv[1:]] or ["A", "B"]
    B1.RES.clear()
    B1.LINES.clear()
    for p in parts:
        {"A": part_a, "B": part_b, "C": part_c}[p]()
    tag = "" if parts == ["A", "B"] else "_" + "".join(parts)
    (OUT / f"batch29_results{tag}.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / f"batch29_results{tag}.json").write_text(json.dumps(B1.RES, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
