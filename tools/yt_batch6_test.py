"""YouTube hunt batch 6 (2026-11-26). Plan: results/yt_hunt/batch6_PLAN.md (written before testing).

  python tools/yt_batch6_test.py     -> results/yt_hunt/batch6_results.txt + batch6_results.json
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

R23.TFMIN.setdefault("m1", 1)
OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
NOSTOP = 50.0                             # "no stop" = 50 ATR away; R rescaled to ATR units


def run_market_sar(B, signals, exit_fn, max_hold=None):
    """Same as L.run_market, but a new trade may fill on the bar the previous one exited (exit and reverse)."""
    rows, busy = [], -1
    o, sp, n = B["o"], B["sp"], B["n"]
    for sig_i, d, stop, targets, opts in sorted(signals, key=lambda x: x[0]):
        fi = sig_i + 1
        if fi >= n or fi < busy:
            continue
        fp = o[fi] + (sp[fi] if d > 0 else 0.0)
        if callable(stop):
            stop = stop(fp)
        if (fp - stop) * d <= 0:
            continue
        risk = abs(fp - stop)
        end = n - 1 if max_hold is None else fi + max_hold
        R, ex = L.walk_custom(B, fi, d, fp, stop, exit_fn(d) if exit_fn else None, [], False, end)
        if not np.isfinite(R):
            continue
        rows.append({"ny": pd.Timestamp(B["t"][fi]), "dir": d, "R": R, "coin": L.coin_matched(B, fi, ex, risk),
                     "bars": ex - fi, "risk": risk, "atr": B["atr"][sig_i]})
        busy = ex
    return rows


def prev(x):
    return np.r_[np.nan, x[:-1]]


# ------------------------------------------------------------------ 1 VWAP + MACD
def vwap_macd(B, win=200):
    c, h, l, v, a = B["c"], B["h"], B["l"], B["v"], B["atr"]
    tp = (h + l + c) / 3
    vw = (pd.Series(tp * v).rolling(win).sum() / pd.Series(v).rolling(win).sum()).to_numpy()
    m, s = L.macd(c)
    hist = m - s
    xu = (m > s) & (prev(m) <= prev(s))
    xd = (m < s) & (prev(m) >= prev(s))
    xu5 = pd.Series(xu).rolling(5).max().to_numpy() > 0
    xd5 = pd.Series(xd).rolling(5).max().to_numpy() > 0
    r = R23.rsi(c, 14)
    vok = v > L.sma(v, 20)
    e200 = B["ema200"]
    up = (c > vw) & (prev(c) <= prev(vw)) & xu5 & (m > s) & (hist > prev(hist)) & (r > 50) & vok & (c > e200)
    dn = (c < vw) & (prev(c) >= prev(vw)) & xd5 & (m < s) & (hist < prev(hist)) & (r < 50) & vok & (c < e200)
    sig = []
    for i in range(250, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        for d, ok in ((1, up[i]), (-1, dn[i])):
            if ok:
                sig.append((i, d, (lambda fp, d=d, x=a[i]: fp - d * 3.0 * x), [], {}))
    ex_l = (c < vw) & (prev(c) < prev(vw))
    ex_s = (c > vw) & (prev(c) > prev(vw))
    return sig, (lambda d: ex_l if d > 0 else ex_s)


# ------------------------------------------------------------------ 2 EMA 50/200 pullback
def ema_pullback(B, asia_skip=False, be=False):
    c, l, h = B["c"], B["l"], B["h"]
    e50, e200 = L.ema(c, 50), L.ema(c, 200)
    hr = pd.DatetimeIndex(B["t"]).hour.to_numpy()
    tg = [(1.0, 0.0), (1.5, 1.0)] if be else [(1.5, 1.0)]
    sig = []
    for i in range(250, B["n"] - 1):
        if asia_skip and not (3 <= hr[i] <= 16):
            continue
        for d in (1, -1):
            if not ((e50[i] - e200[i]) * d > 0 and (c[i] - e50[i]) * d > 0 and (c[i - 1] - e50[i - 1]) * d < 0):
                continue
            j = i - 1
            while j > i - 31 and (c[j - 1] - e50[j - 1]) * d < 0:
                j -= 1
            if j <= i - 31:
                continue
            st = l[j:i + 1].min() if d > 0 else h[j:i + 1].max()
            sig.append((i, d, st, tg, {"in_R": True, "be": be}))
    return sig


# ------------------------------------------------------------------ 3 Bollinger no stop (always in)
def bb_nostop(B, stop_atr=None):
    c, a = B["c"], B["atr"]
    mid = L.sma(c, 20)
    sd = pd.Series(c).rolling(20).std(ddof=0).to_numpy()
    ub, lb = mid + 2 * sd, mid - 2 * sd
    k = NOSTOP if stop_atr is None else stop_atr
    sig = []
    for i in range(25, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        if c[i] > ub[i]:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + k * x), [], {}))
        elif c[i] < lb[i]:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - k * x), [], {}))
    return sig, (lambda d: (c > ub) if d > 0 else (c < lb))


# ------------------------------------------------------------------ 4 Bollinger 30 + RSI 13
def bb_rsi(B, stop_mult=2.0, shorts=False):
    c = B["c"]
    mid = L.sma(c, 30)
    sd = pd.Series(c).rolling(30).std(ddof=0).to_numpy()
    ub, lb = mid + 2 * sd, mid - 2 * sd
    r = R23.rsi(c, 13)
    a = L.tv_atr(B, 14)
    sig = []
    for i in range(40, B["n"] - 1):
        if c[i] < lb[i] and r[i] < 30:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - stop_mult * x), [(mid[i], 1.0)], {}))
        elif shorts and c[i] > ub[i] and r[i] > 70:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + stop_mult * x), [(mid[i], 1.0)], {}))
    return sig


# ------------------------------------------------------------------ 5 Renko z-score
def renko(c, b):
    """Bricks from closes: returns brick close/high/low and the bar index each brick formed on."""
    hi, lo = np.floor(c[0] / b) * b + b, np.floor(c[0] / b) * b
    bc, bh, bl, bi = [], [], [], []
    for i, x in enumerate(c):
        while x >= hi + b:
            bc.append(hi + b); bh.append(hi + b); bl.append(hi); bi.append(i)
            lo, hi = hi, hi + b
        while x <= lo - b:
            bc.append(lo - b); bh.append(lo); bl.append(lo - b); bi.append(i)
            hi, lo = lo, lo - b
    return np.array(bc), np.array(bh), np.array(bl), np.array(bi, int)


def renko_state(c, n, b):
    """Per bar: +1/-1 = z above/below its MA at the last brick formed so far (0 before), plus brick arrays."""
    bc, bh, bl, bi = renko(c, b)
    s = pd.Series(bc)
    z = ((s - s.rolling(20).mean()) / s.rolling(20).std(ddof=0)).to_numpy()
    zm = pd.Series(z).rolling(20).mean().to_numpy()
    st_b = np.where(np.isfinite(zm), np.sign(z - zm), 0)
    state = np.zeros(n)
    last_b = np.full(n, -1)
    if len(bi):
        lastpos = pd.Series(np.arange(len(bi))).groupby(bi).last()
        state[lastpos.index] = st_b[lastpos.to_numpy()]
        last_b[lastpos.index] = lastpos.to_numpy()
        state = pd.Series(np.where(last_b >= 0, state, np.nan)).ffill().fillna(0).to_numpy()
        last_b = pd.Series(np.where(last_b >= 0, last_b, np.nan)).ffill().fillna(-1).to_numpy().astype(int)
    return state, last_b, bh, bl


def renko_z(B, b, filt_b=None):
    c, n = B["c"], B["n"]
    state, last_b, bh, bl = renko_state(c, n, b)
    fstate = renko_state(c, n, filt_b)[0] if filt_b else None
    ps = prev(state)
    upf = (state > 0) & (ps <= 0) & np.isfinite(ps)
    dnf = (state < 0) & (ps >= 0) & np.isfinite(ps)
    uk = (pd.DatetimeIndex(B["t"]).hour.to_numpy() + 5) % 24
    sig = []
    for i in range(1, n - 1):
        if not (upf[i] or dnf[i]) or not (7 <= uk[i] <= 20) or last_b[i] < 5:
            continue
        d = 1 if upf[i] else -1
        if fstate is not None and fstate[i] != d:
            continue
        j = last_b[i]
        st = bl[j - 4:j + 1].min() if d > 0 else bh[j - 4:j + 1].max()
        sig.append((i, d, st, [], {}))
    return sig, (lambda d: dnf if d > 0 else upf)


# ------------------------------------------------------------------ 6 index ROC timing
def roc_timing(ticker="SPY", N=126, every=15, start="2000-01-01", cost=0.0005):
    P = B2.adj(ticker).dropna()
    roc = P / P.shift(N) - 1
    r = P.pct_change().fillna(0.0)
    idx = P.index
    w = pd.Series(np.nan, index=idx)
    first = idx.searchsorted(pd.Timestamp(start))
    for k in range(first, len(idx), every):
        if np.isfinite(roc.iloc[k]):
            w.iloc[k] = 1.0 if roc.iloc[k] > 0 else 0.0
    w = w.ffill().fillna(0.0).shift(1).fillna(0.0)        # decided at close k, traded at close k+1
    ret = w.shift(1).fillna(0.0) * r - cost * w.diff().abs().fillna(0.0)
    ret, bh = ret.iloc[first:], r.iloc[first:]
    return (1 + ret).cumprod(), (1 + bh).cumprod(), int((w.iloc[first:].diff().abs() > 0).sum())


def inv_line(key, label, eq, bh, t):
    a, b = B1.stats_equity(bh), B1.stats_equity(eq)
    ok = b[2] > a[2] and b[1] > a[1] and b[0] >= a[0] - 1.0
    say(f"   {label}: CAGR {b[0]:.1f}%, worst drop {b[1]:.0f}%, Sharpe {b[2]:.2f} | hold {t} {a[0]:.1f}%, {a[1]:.0f}%, {a[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"cagr": round(b[0], 2), "dd": round(b[1], 1), "sharpe": round(b[2], 2), "bh_cagr": round(a[0], 2),
                   "bh_dd": round(a[1], 1), "bh_sharpe": round(a[2], 2), "pass": bool(ok)}


# ------------------------------------------------------------------ runners
def run(markets, tf, fn, sar=False, scale=None):
    out = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        res = fn(B)
        sig, exf = res if isinstance(res, tuple) else (res, None)
        rows = run_market_sar(B, sig, exf) if sar else L.run_market(B, sig, exf)
        for r in rows:
            if scale:
                r["R"] *= scale
                r["coin"] *= scale
            r.update(market=m, tf=tf.upper())
            out.append(r)
    return out


def med_atr(m, tf):
    return float(np.nanmedian(R23.load(m, tf)["atr"]))


def main():
    B1.LINES.clear()
    B1.RES.clear()
    MK = E.MARKETS
    say("HUNT BATCH 6 - results (plan: results/yt_hunt/batch6_PLAN.md)\n")
    # 1 -------------------------------------------------------------------------------
    say("== 1 VWAP + MACD momentum, H4, exit 2 closes past VWAP, 3 ATR stop (Quant Tactics)")
    for w in (200, 50):
        B1.summarize(f"3oNAwWjmuuo_crypto_{w}", run(["BTCUSD", "ETHUSD"], "h4", lambda B, w=w: vwap_macd(B, w)), f"BTC + ETH H4 VWAP {w}")
        B1.summarize(f"3oNAwWjmuuo_{w}", run(MK, "h4", lambda B, w=w: vwap_macd(B, w)), f"11 markets H4 VWAP {w}")
    # 2 -------------------------------------------------------------------------------
    say("\n== 2 EMA 50/200 pullback, stop at the dip low, 1.5R (The Philanthropic Trader)")
    for key, lab, kw in (("a", "as video", {}), ("b", "skip Asia", {"asia_skip": True}),
                         ("c", "skip Asia + stop to entry at 1R", {"asia_skip": True, "be": True})):
        B1.summarize(f"jI7A8xF14Wg_gold_{key}", run(["GOLD"], "m1", lambda B, k=kw: ema_pullback(B, **k)), f"GOLD M1 {lab}")
        B1.summarize(f"jI7A8xF14Wg_m1_{key}", run(MK, "m1", lambda B, k=kw: ema_pullback(B, **k)), f"10 markets M1 {lab}")
        B1.summarize(f"jI7A8xF14Wg_m5_{key}", run(MK, "m5", lambda B, k=kw: ema_pullback(B, **k)), f"11 markets M5 {lab}")
    # 3 -------------------------------------------------------------------------------
    say("\n== 3 Bollinger 20/2 daily, sell above / buy below, no stop, exit at the other band (Trading Strategy Testing)")
    say("   (no stop: results in units of entry ATR)")
    B1.summarize("jSv-rx8qEv0_eur", run(["EURUSD"], "d1", bb_nostop, sar=True, scale=NOSTOP), "EURUSD D1 no stop (ATR units)")
    B1.summarize("jSv-rx8qEv0", run(MK, "d1", bb_nostop, sar=True, scale=NOSTOP), "11 markets D1 no stop (ATR units)")
    B1.summarize("jSv-rx8qEv0_2atr", run(MK, "d1", lambda B: bb_nostop(B, 2.0), sar=True), "11 markets D1 with 2 ATR stop")
    # 4 -------------------------------------------------------------------------------
    say("\n== 4 Bollinger 30/2 + RSI 13 < 30, target middle band, long only, H1 (Trading Steady)")
    for k in (1.0, 2.0):
        B1.summarize(f"FHbJi8Qg-js_us500_{k:g}", run(["US500Cash"], "h1", lambda B, k=k: bb_rsi(B, k)), f"US500 H1 stop {k:g} ATR")
        B1.summarize(f"FHbJi8Qg-js_us100_{k:g}", run(["US100Cash"], "h1", lambda B, k=k: bb_rsi(B, k)), f"US100 H1 stop {k:g} ATR")
        B1.summarize(f"FHbJi8Qg-js_{k:g}", run(MK, "h1", lambda B, k=k: bb_rsi(B, k)), f"11 markets H1 stop {k:g} ATR, longs")
    B1.summarize("FHbJi8Qg-js_ls", run(MK, "h1", lambda B: bb_rsi(B, 2.0, shorts=True)), "11 markets H1 stop 2 ATR, long + short")
    # 5 -------------------------------------------------------------------------------
    say("\n== 5 Renko z-score / MA cross, stop at the 5-brick turning point, exit on the opposite cross (TheStopHunter)")
    ao = med_atr("OILCash", "m5")
    kk = 0.15 / ao
    say(f"   $0.15 brick on oil = {kk:.1f} x median M5 ATR; same multiple elsewhere")
    for b in (0.15, 0.10, 0.05):
        B1.summarize(f"d69TULTp3FQ_oil_{b}", run(["OILCash"], "m5", lambda B, b=b: renko_z(B, b), sar=True), f"OILCash M5 brick ${b:.2f}")
    B1.summarize("d69TULTp3FQ_oil_dual", run(["OILCash"], "m5", lambda B: renko_z(B, 0.075, 0.25), sar=True), "OILCash M5 dual $0.075 / filter $0.25")
    mk = {m: kk * med_atr(m, "m5") for m in MK}
    B1.summarize("d69TULTp3FQ", run(MK, "m5", lambda B: renko_z(B, mk[B["m"]]), sar=True), "11 markets M5 brick = oil multiple")
    B1.summarize("d69TULTp3FQ_dual", run(MK, "m5", lambda B: renko_z(B, mk[B["m"]] / 2, mk[B["m"]] * 0.25 / 0.15), sar=True),
                 "11 markets M5 dual filter")
    # 6 -------------------------------------------------------------------------------
    say("\n== 6 Index ROC timing, check every 15 trading days, ROC > 0 = 100% index else cash (Markets With Vishesh)")
    for t in ("SPY", "QQQ", "EFA"):
        for N in (63, 126, 252):
            eq, bh, sw = roc_timing(t, N, start={"SPY": "2000-01-01", "QQQ": "2001-01-01", "EFA": "2002-01-01"}[t])
            inv_line(f"2kdAJwZOPAI_{t}_{N}", f"{t} ROC {N}d ({sw} switches)", eq, bh, t)
    (OUT / "batch6_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch6_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
