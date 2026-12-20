"""YouTube hunt batch 21 (2026-11-27). Plan: results/yt_hunt/batch21_PLAN.md (written before testing).

  python tools/yt_batch21_test.py    -> results/yt_hunt/batch21_results.txt + batch21_results.json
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


# ------------------------------------------------------------------ 1 14-bar extreme fade at the open
def extreme_fade(B, stop_pct=0.0073, tgt_pct=0.0052):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    mins = (t.hour * 60 + t.minute).to_numpy()
    fri = np.asarray(t.weekday == 4)
    close_at = np.where(fri, 13 * 60 + 40, 16 * 60 + 32)
    ok_bar = mins < close_at
    dkey = np.asarray(t.normalize().asi8)
    last_ok = pd.Series(np.where(ok_bar, np.arange(n), -1)).groupby(dkey).transform("max").to_numpy()
    ll = pd.Series(l).rolling(14).min().shift(1).to_numpy()
    hh = pd.Series(h).rolling(14).max().shift(1).to_numpy()
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    a60 = pd.Series(tr).rolling(60).mean().to_numpy()
    day = t.normalize()
    rows, busy = [], -1
    for i in range(80, n - 1):
        if i <= busy or mins[i] >= close_at[i]:
            continue
        d = 1 if (o[i] < ll[i] and o[i - 1] >= ll[i - 1]) else -1 if (o[i] > hh[i] and o[i - 1] <= hh[i - 1]) else 0
        if not d or not np.isfinite(a60[i]):
            continue
        end = max(int(last_ok[i]), i)
        fp = o[i] + (sp[i] if d > 0 else 0.0)
        stop = fp * (1 - d * stop_pct)
        tgt = fp * (1 + d * tgt_pct)
        # move the stop to entry after a 3 x ATR(60) move: emulate with a trail line that jumps to entry
        trail = np.full(n, np.nan)
        hit = None
        for k in range(i, end + 1):
            if (d > 0 and h[k] - fp >= 3 * a60[i]) or (d < 0 and fp - l[k] >= 3 * a60[i]):
                hit = k
                break
        if hit is not None and hit + 1 <= end:
            trail[hit:end + 1] = fp
        R, ex = L.walk_custom(B, i, d, fp, stop, None, [(tgt, 1.0)], False, end, trail)
        if np.isfinite(R):
            rows.append({"ny": t[i], "dir": d, "R": R, "market": B["m"], "tf": "", "coin": L.coin_matched(B, i, ex, abs(fp - stop))})
            busy = ex
    return rows


# ------------------------------------------------------------------ 2 Minervini trend template + contraction breakout
def minervini(cost=0.001, start="1996-01-01", n_rand=5, seed=11, contr_k=0.5, tgt_R=3.0, use_rank=True, want_sig=False):
    P = pd.read_pickle(ROOT / "data/sp500/prices.pkl", compression="gzip")
    O, H, Lo, C = (P[k].astype(float) for k in ("Open", "High", "Low", "Close"))
    s50, s150, s200 = C.rolling(50).mean(), C.rolling(150).mean(), C.rolling(200).mean()
    lo52, hi52 = Lo.rolling(252).min(), H.rolling(252).max()
    r12 = C / C.shift(252) - 1
    rank = r12.rank(axis=1, pct=True)
    tmpl = (C > s50) & (s50 > s150) & (s150 > s200) & (s200 > s200.shift(20)) & (C >= 1.3 * lo52) & (C >= 0.75 * hi52) & ((rank >= 0.7) if use_rank else True)
    h15, l15 = H.rolling(15).max(), Lo.rolling(15).min()
    h60, l60 = H.rolling(60).max(), Lo.rolling(60).min()
    contr = (h15 - l15) < contr_k * (h60 - l60)
    brk = C > h15.shift(1)
    sig_df = tmpl & contr.shift(1) & brk
    if want_sig:
        return sig_df, r12
    sig = sig_df.to_numpy()
    idx = C.index
    Ov, Hv, Lv, Cv, S50 = O.to_numpy(), H.to_numpy(), Lo.to_numpy(), C.to_numpy(), s50.to_numpy()
    L15 = l15.shift(1).to_numpy()
    k0 = idx.searchsorted(pd.Timestamp(start))

    def walk(i, j, stop_pct=None):
        e = i + 1
        if e >= len(idx) or not np.isfinite(Ov[e, j]):
            return None
        ep = Ov[e, j]
        stop = max(L15[i, j], ep * 0.92) if stop_pct is None else ep * (1 - stop_pct)
        if not np.isfinite(stop) or stop >= ep:
            return None
        risk = ep - stop
        tgt = ep + tgt_R * risk
        k = e
        px = None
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
            if np.isfinite(S50[k, j]) and cl < S50[k, j]:
                px = Ov[k + 1, j] if k + 1 < len(idx) and np.isfinite(Ov[k + 1, j]) else cl
                k += 1
                break
        if px is None:
            px = Cv[-1, j]
        pnl = px * (1 - cost) - ep * (1 + cost)
        return pnl / risk, pnl / ep, k, (ep - stop) / ep

    rng = np.random.default_rng(seed)
    rows, busy = [], {}
    for i in range(k0, len(idx) - 1):
        for j in np.where(sig[i])[0]:
            if busy.get(j, -1) >= i:
                continue
            r = walk(i, j)
            if r is None:
                continue
            R, pct, ex, sp = r
            busy[j] = ex
            live = np.where(np.isfinite(Ov[i + 1]) & np.isfinite(Cv[max(i - 260, 0)]))[0]
            rr = [walk(i, int(q), sp) for q in rng.choice(live, n_rand)]
            rr = [x[0] for x in rr if x is not None]
            rows.append({"ny": idx[i + 1], "R": R, "pct": pct, "coin": np.mean(rr) if rr else np.nan, "days": ex - i - 1})
    return pd.DataFrame(rows)


def stock_line(key, label, df):
    n, mu, t = tstat(df.R)
    s = df.sort_values("ny").R.to_numpy()
    h1, h2 = s[:len(s) // 2].mean(), s[len(s) // 2:].mean()
    coin = df.coin.mean()
    ok = t >= 3 and mu > coin + 0.02 and h1 > 0 and h2 > 0
    say(f"   {label}: {n} trades, win {100 * (df.R > 0).mean():.0f}%, avg {mu:+.3f}R ({100 * df.pct.mean():+.2f}% per trade), t {t:+.1f},"
        f" halves {h1:+.3f}/{h2:+.3f}, random entries same exits {coin:+.3f}R, held {df.days.mean():.0f} days -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"trades": int(n), "avgR": round(float(mu), 3), "t": round(float(t), 2), "coin": round(float(coin), 3),
                   "win": round(100 * float((df.R > 0).mean()), 1), "pass": bool(ok)}


# ------------------------------------------------------------------ 3 oil weekday rule
def oil_weekday(cost_mult=1.0):
    B = R23.load("OILCash", "d1")
    c, sp, n = B["c"], B["sp"] * cost_mult, B["n"]
    t = pd.DatetimeIndex(B["t"]) + pd.Timedelta(hours=7)          # NY 17:00 label -> broker trading date
    C = B["C"]
    wd = np.asarray(t.weekday)
    rets = []
    for i in range(1, n):
        prev = i - 1
        if wd[prev] == 3 and wd[i] == 4:                                       # Thu close -> Fri close, long
            r = (c[i] - c[prev] - sp[prev]) / c[prev] + C["swl"] / c[prev]
            rets.append((t[i], "long Thu-Fri", r))
        elif wd[prev] == 4 and wd[i] == 0:                                     # Fri close -> Mon close, short
            r = (c[prev] - c[i] - sp[i]) / c[prev] + 3 * C["sws"] / c[prev]
            rets.append((t[i], "short Fri-Mon", r))
    df = pd.DataFrame(rets, columns=["t", "leg", "r"])
    allday = pd.Series((c[1:] - c[:-1]) / c[:-1])
    for leg, g in list(df.groupby("leg")) + [("both legs", df)]:
        k, mu, tt = tstat(g.r)
        rand = [allday.sample(len(g), replace=True, random_state=s).mean() * (1 if "long" in leg else -1 if "short" in leg else 0) for s in range(300)]
        beat = 100 * np.mean(mu > np.array(rand)) if leg != "both legs" else np.nan
        y0 = g[g.t < "2019-01-01"].r.mean() * 100
        y1 = g[g.t >= "2019-01-01"].r.mean() * 100
        say(f"   OIL D1 {leg}: {k} trades, avg {100 * mu:+.3f}%, t {tt:+.1f}, win {100 * (g.r > 0).mean():.0f}%, 2010-18 {y0:+.3f}% / 2019-26 {y1:+.3f}%"
            + (f", beats {beat:.0f}% of random days" if np.isfinite(beat) else ""))
        B1.RES[f"uZnmmJVqe9Q_{leg}"] = {"trades": int(k), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2)}


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 21 - results (plan: results/yt_hunt/batch21_PLAN.md)\n")
    say("== 1 Open beyond the 14-bar extreme -> fade it, 79/56 pip stop/target, break-even after 3 ATR(60) (ForexDominant)")
    R23.TFMIN.setdefault("m15", 15)
    B = R23.load("EURUSD", "m15")
    B1.summarize("Sr9gkLKhORc_m15", extreme_fade(B), "EURUSD M15 2022-26 (video)")
    B = R23.load("EURUSD", "h1")
    B1.summarize("Sr9gkLKhORc_h1", extreme_fade(B), "EURUSD H1 2010-26")
    rows = []
    for m in MK:
        rows += extreme_fade(R23.load(m, "m15"))
    B1.summarize("Sr9gkLKhORc_11", rows, "11 markets M15 (stop/target as % of price)")

    say("\n== 2 Minervini trend template + contraction breakout, S&P 500 stocks daily (The Backtested Trader)")
    df = minervini()
    stock_line("WJS0YjrdJac_all", "1996-2026", df)
    stock_line("WJS0YjrdJac_2016", "2016-2026", df[df.ny >= "2016-01-01"])

    say("\n== 3 Oil weekday rule: long Thursday-Friday, short Friday-Monday (screened video uZnmmJVqe9Q)")
    oil_weekday()
    (OUT / "batch21_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch21_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
