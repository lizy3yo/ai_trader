"""YouTube hunt batch 4 (2026-11-26). Plan: results/yt_hunt/batch4_PLAN.md (written before testing).

  python tools/yt_batch4_test.py     -> results/yt_hunt/batch4_results.txt + batch4_results.json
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

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


# ------------------------------------------------------------------ 1 noise-area intraday breakout
def noise_area(m, use_vwap=True, tf="m30", look=14, step=1, sp_mult=1.0, side=0):
    """Zarattini noise area. tf bars; checks every `step` bars from the 10:00 close; side 0 both, 1 long only, -1 short only."""
    bm = {"m30": 30, "m15": 15}[tf]
    ns = 390 // bm
    B = R23.load(m, tf)
    t = pd.DatetimeIndex(B["t"])
    d = pd.DataFrame({"o": B["o"], "h": B["h"], "l": B["l"], "c": B["c"], "v": B["v"], "sp": B["sp"] * sp_mult}, index=t)
    mins = d.index.hour * 60 + d.index.minute
    d = d[(mins >= 570) & (mins < 960)]
    d["day"] = d.index.normalize()
    d["slot"] = ((d.index.hour * 60 + d.index.minute) - 570) // bm
    P = {k: d.pivot_table(index="day", columns="slot", values=k, aggfunc="first") for k in ("o", "h", "l", "c", "v", "sp")}
    full = (P["c"].notna().sum(axis=1) == ns).to_numpy()
    dayidx = pd.DatetimeIndex(P["c"].index[full])
    for k in P:
        P[k] = P[k].to_numpy(float)[full]
    days = P["c"].shape[0]
    o0 = P["o"][:, 0]
    move = np.abs(P["c"] / o0[:, None] - 1)
    tp = (P["h"] + P["l"] + P["c"]) / 3
    vw = np.cumsum(tp * P["v"], axis=1) / np.cumsum(P["v"], axis=1)
    first = 30 // bm - 1                                  # slot whose close is 10:00
    checks = list(range(first, ns - 1, step))
    daily, trades = np.zeros(days), []
    for i in range(look + 1, days):
        sig = move[i - look:i].mean(axis=0)
        pc = P["c"][i - 1, ns - 1]
        ub = max(o0[i], pc) * (1 + sig)
        lb = min(o0[i], pc) * (1 - sig)
        pos, ent, pnl = 0, 0.0, 0.0
        for k in checks:                                  # decide on slot k close, fill at slot k+1 open
            c = P["c"][i, k]
            new, exited = pos, 0
            if pos == 1 and c < (max(ub[k], vw[i, k]) if use_vwap else ub[k]):
                new, exited = 0, 1
            if pos == -1 and c > (min(lb[k], vw[i, k]) if use_vwap else lb[k]):
                new, exited = 0, -1
            if new == 0:
                want = 1 if c > ub[k] else (-1 if c < lb[k] else 0)
                if want != exited and (side == 0 or want == side):
                    new = want
            if new != pos:
                px, s = P["o"][i, k + 1], P["sp"][i, k + 1]
                if pos != 0:
                    r = ((px - ent) if pos > 0 else (ent - px - s)) / o0[i]
                    pnl += r
                    trades.append({"ny": dayidx[i], "dir": pos, "pct": r})
                if new != 0:
                    ent = px + (s if new > 0 else 0)
                pos = new
        if pos != 0:
            px, s = P["c"][i, ns - 1], P["sp"][i, ns - 1]
            r = ((px - ent) if pos > 0 else (ent - px - s)) / o0[i]
            pnl += r
            trades.append({"ny": dayidx[i], "dir": pos, "pct": r})
        daily[i] = pnl
    cc = pd.Series(P["c"][:, ns - 1], index=dayidx)
    ret = pd.Series(daily, index=dayidx).iloc[look + 1:]
    vol = cc.pct_change().rolling(14).std().shift(1).reindex(ret.index)
    lev = np.minimum(4.0, 0.02 / vol).fillna(1.0)
    return pd.DataFrame(trades), ret, ret * lev, cc.reindex(ret.index)


def eq_stats(r: pd.Series):
    eq = (1 + r).cumprod()
    return B1.stats_equity(eq)


# ------------------------------------------------------------------ 2 TQQQ / GLD / BIL band rebalance
def band_rebalance(start="2010-03-01", lo=0.7, hi=1.3, cost=0.0005):
    P = pd.concat({t: B2.adj(t) for t in ("TQQQ", "GLD", "BIL")}, axis=1).dropna()
    P = P[P.index >= start]
    r = P.pct_change().fillna(0.0)
    me = P.index.to_series().groupby(P.index.to_period("M")).max().values
    me = set(pd.DatetimeIndex(me))
    h = np.array([1 / 3, 1 / 3, 1 / 3])
    vals, n_tr = [], 0
    for dte, rr in r.iterrows():
        h = h * (1 + rr.to_numpy())
        if dte in me:
            base = h.sum() / 3
            for j in (0, 1):
                if h[j] > hi * base:
                    x = h[j] - base
                    h[j] -= x
                    h[2] += x * (1 - cost)
                    n_tr += 1
                elif h[j] < lo * base:
                    x = min(base - h[j], h[2])
                    h[2] -= x
                    h[j] += x * (1 - cost)
                    n_tr += 1
        vals.append(h.sum())
    return pd.Series(vals, index=r.index), n_tr


# ------------------------------------------------------------------ 3 ETF momentum rotation
UNIV = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLB", "XLU", "EFA", "EEM", "GLD", "TLT"]


def momentum_rotation(top=2, keep=4, start="2004-01-01", cost=0.0005, lag=0, univ=None):
    UNIV = univ or globals()["UNIV"]
    P = pd.concat({t: B2.adj(t) for t in UNIV}, axis=1).dropna()
    M = P.resample("ME").last()
    score = (M / M.shift(1) - 1) + (M / M.shift(2) - 1)
    r = P.pct_change().fillna(0.0)
    hold, w, vals, v, swaps = [], pd.Series(0.0, index=UNIV), [], 1.0, 0
    me = {M.index[i]: i for i in range(len(M))}
    mdays = P.index.to_series().groupby(P.index.to_period("M")).max()
    mdays = {d: pd.Timestamp(p.end_time).normalize().replace(day=1) for p, d in mdays.items()}
    started, pend = False, []
    for dte, rr in r.iterrows():
        if started:
            v *= 1 + float((w * rr).sum())
        if dte in mdays and dte >= pd.Timestamp(start):
            key = M.index[M.index.to_period("M") == dte.to_period("M")][0]
            s = score.loc[key].dropna().sort_values(ascending=False)
            if len(s) == len(UNIV):
                rank = {t: i + 1 for i, t in enumerate(s.index)}
                new = [t for t in hold if rank[t] <= keep]
                for t in s.index:
                    if len(new) >= top:
                        break
                    if t not in new:
                        new.append(t)
                swaps += len(set(new) - set(hold))
                nw = pd.Series(0.0, index=UNIV)
                nw[new] = 1.0 / top
                pend.append([lag, nw])
                hold, started = new, True
        while pend and pend[0][0] <= 0:
            nw = pend.pop(0)[1]
            v *= 1 - cost * float((nw - w).abs().sum())
            w = nw
        for q in pend:
            q[0] -= 1
        if started:
            vals.append((dte, v))
    s = pd.Series(dict(vals))
    return s, swaps


# ------------------------------------------------------------------ 4 Hull Suite + CMO
def wma(x, n):
    w = np.arange(1, n + 1, dtype=float)
    return pd.Series(x).rolling(n).apply(lambda a: np.dot(a, w) / w.sum(), raw=True).to_numpy()


def hma(x, n):
    return wma(2 * wma(x, n // 2) - wma(x, n), int(np.sqrt(n)))


def hull_cmo(B):
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    src = (h + l + 2 * c) / 4
    hm = hma(src, 9)
    up = np.r_[False, False, hm[2:] > hm[:-2]]
    dn = np.r_[False, False, hm[2:] < hm[:-2]]
    smma, sma800 = B3.rma(c, 100), L.sma(c, 800)
    ds = np.diff(src, prepend=src[0])
    su = pd.Series(np.clip(ds, 0, None)).rolling(200).sum().to_numpy()
    sd = pd.Series(np.clip(-ds, 0, None)).rolling(200).sum().to_numpy()
    cmo = 100 * (su - sd) / np.where(su + sd > 0, su + sd, np.nan)
    cmo_e = pd.Series(cmo).ewm(span=20, adjust=False).mean().to_numpy()
    a50 = B3.rma(L.true_range(B), 50)
    sig = []
    for i in range(810, n - 1):
        if up[i] and not up[i - 1] and c[i] > smma[i] and c[i] > sma800[i] and cmo[i] > cmo_e[i]:
            sig.append((i, 1, c[i] - 2 * a50[i], [(1.0, 0.5), (2.0, 0.5)], {"in_R": True, "be": True}))
        elif dn[i] and not dn[i - 1] and c[i] < smma[i] and c[i] < sma800[i] and cmo[i] < cmo_e[i]:
            sig.append((i, -1, c[i] + 2 * a50[i], [(1.0, 0.5), (2.0, 0.5)], {"in_R": True, "be": True}))
    return sig


# ------------------------------------------------------------------ 5 BB breakout + Force Index exit
def bb_force(B, stop_mult=2.0, use_ema=True, delay=0):
    c, n = B["c"], B["n"]
    mid = L.sma(c, 40)
    sd = pd.Series(c).rolling(40).std(ddof=0).to_numpy()
    ub = mid + 2.5 * sd
    fi = pd.Series(np.diff(c, prepend=c[0]) * B["v"]).ewm(span=55, adjust=False).mean().to_numpy()
    ex = (fi < 0) & np.r_[False, fi[:-1] >= 0]
    a = B["atr"]
    sig = [(i + delay, 1, c[i] - stop_mult * a[i], [], {}) for i in range(210, n - 1 - delay)
           if c[i] > ub[i] and c[i - 1] <= ub[i - 1] and (c[i] > B["ema200"][i] or not use_ema) and np.isfinite(a[i])]
    return sig, ex


# ------------------------------------------------------------------ 6 %B + AO + ADX + EMA stack
def stack_sig(B, tp_l, sl_l, tp_s, sl_s, ao_abs=None):
    h, l, c, n = B["h"], B["l"], B["c"], B["n"]
    e5, e21, e50, e200 = (L.ema(c, k) for k in (5, 21, 50, 200))
    mid = L.sma(c, 20)
    sd = pd.Series(c).rolling(20).std(ddof=0).to_numpy()
    pb = (c - (mid - 2 * sd)) / np.where(sd > 0, 4 * sd, np.nan)
    _, _, adx = B3.dmi(B)
    med = (h + l) / 2
    ao = L.sma(med, 5) - L.sma(med, 34)
    thr = np.full(n, ao_abs) if ao_abs is not None else 0.0007 * c
    sig = []
    for i in range(210, n - 1):
        if adx[i] <= 15:
            continue
        if e5[i] > e21[i] and e50[i] > e200[i] and pb[i] > 0.75 and ao[i] > thr[i]:
            sig.append((i, 1, (lambda fp, s=sl_l: fp * (1 - s)), [(tp_l / sl_l, 1.0)], {"in_R": True}))
        elif e5[i] < e21[i] and e50[i] < e200[i] and pb[i] < 0.25 and ao[i] < -thr[i]:
            sig.append((i, -1, (lambda fp, s=sl_s: fp * (1 + s)), [(tp_s / sl_s, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 7 UT Bot (2, 6) + Schaff Trend Cycle
def stc(c, cycle=80, fast=27, slow=50):
    m = L.ema(c, fast) - L.ema(c, slow)
    n = len(c)
    f1, pf, f2, out = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    ms = pd.Series(m)
    lo, hi = ms.rolling(cycle, min_periods=1).min().to_numpy(), ms.rolling(cycle, min_periods=1).max().to_numpy()
    for i in range(n):
        rng = hi[i] - lo[i]
        f1[i] = (m[i] - lo[i]) / rng * 100 if rng > 0 else (f1[i - 1] if i else 0)
        pf[i] = f1[i] if i == 0 else pf[i - 1] + 0.5 * (f1[i] - pf[i - 1])
    ps = pd.Series(pf)
    lo2, hi2 = ps.rolling(cycle, min_periods=1).min().to_numpy(), ps.rolling(cycle, min_periods=1).max().to_numpy()
    for i in range(n):
        rng = hi2[i] - lo2[i]
        f2[i] = (pf[i] - lo2[i]) / rng * 100 if rng > 0 else (f2[i - 1] if i else 0)
        out[i] = f2[i] if i == 0 else out[i - 1] + 0.5 * (f2[i] - out[i - 1])
    return out


def ut_stc(B):
    buy, sell = B3.ut_bot(B, key=2.0, n=6)
    s = stc(B["c"])
    h, l, n = B["h"], B["l"], B["n"]
    sig = []
    for i in range(200, n - 1):
        if buy[i] and s[i] < 25 and s[i] > s[i - 1]:
            sig.append((i, 1, l[i - 9:i + 1].min(), [(1.5, 1.0)], {"in_R": True}))
        elif sell[i] and s[i] > 75 and s[i] < s[i - 1]:
            sig.append((i, -1, h[i - 9:i + 1].max(), [(1.5, 1.0)], {"in_R": True}))
    return sig


def run_set(key, label, markets, tf, fn, exit_fn=None):
    rows = []
    for m in markets:
        B = R23.load(m, tf)
        if B is None:
            continue
        out = fn(B)
        sig, ex = out if isinstance(out, tuple) else (out, None)
        for r in L.run_market(B, sig, (lambda d, e=ex: e) if ex is not None else None):
            r.update(market=m, tf=tf.upper())
            rows.append(r)
    B1.summarize(key, rows, label)
    return pd.DataFrame(rows)


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 4 - results (plan: results/yt_hunt/batch4_PLAN.md)\n")
    # 1 noise area -------------------------------------------------------------
    say("== 1 Noise-area intraday breakout with VWAP trail, flat at 16:00 (Quantified Strategies / Zarattini paper)")
    for m in ("US500Cash", "US100Cash"):
        for vw in (True, False):
            tr, ret, lev, cc = noise_area(m, vw)
            n_, mu, tt = tstat(tr.pct)
            s = tr.sort_values("ny").pct.to_numpy()
            h1, h2 = s[:len(s) // 2].mean(), s[len(s) // 2:].mean()
            dl = ret.groupby(ret.index.year).sum()
            a, b, bh = eq_stats(ret), eq_stats(lev), eq_stats(cc.pct_change().fillna(0))
            say(f"   {m} {'VWAP trail' if vw else 'band only '}: {n_} trades, win {100 * (tr.pct > 0).mean():.0f}%, avg {100 * mu:+.3f}% per trade, t {tt:+.1f},"
                f" halves {100 * h1:+.3f}/{100 * h2:+.3f}% | unlevered {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f}"
                f" | paper sizing (2% vol, max 4x) {b[0]:.1f}%/yr, drop {b[1]:.0f}%, Sharpe {b[2]:.2f} | buy-hold {bh[0]:.1f}%/yr, drop {bh[1]:.0f}%, Sharpe {bh[2]:.2f}")
            say("      by year (unlevered %): " + " ".join(f"{y}:{100 * v:+.0f}" for y, v in dl.items()))
            if vw:
                B1.RES[f"AODLb0npbeM_{m}"] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 4), "t": round(float(tt), 2),
                                              "cagr": round(a[0], 1), "dd": round(a[1], 1), "sharpe": round(a[2], 2),
                                              "lev_cagr": round(b[0], 1), "lev_dd": round(b[1], 1), "lev_sharpe": round(b[2], 2),
                                              "bh_cagr": round(bh[0], 1), "bh_sharpe": round(bh[2], 2), "halves": [round(100 * h1, 3), round(100 * h2, 3)]}
    # 2 TQQQ band -------------------------------------------------------------
    say("\n== 2 TQQQ / GLD / BIL thirds with +-30% bands, monthly check (Jacob Analyzing)")
    eq, ntr = band_rebalance()
    spy = B2.adj("SPY").reindex(eq.index).ffill()
    qqq = B2.adj("QQQ").reindex(eq.index).ffill()
    B2.inv_line("OSxKaVSvHM4", f"2010-03 -> 2026-11 ({ntr} rebalances)", eq, spy)
    q = B1.stats_equity(qqq)
    say(f"      QQQ same window: {q[0]:.1f}%/yr, worst drop {q[1]:.0f}%, Sharpe {q[2]:.2f}")
    for a_, b_ in (("2010-03-01", "2018-01-01"), ("2018-01-01", "2027-01-01")):
        x = eq[(eq.index >= a_) & (eq.index < b_)]
        y = spy.reindex(x.index)
        s1, s2 = B1.stats_equity(x), B1.stats_equity(y)
        say(f"      {a_[:4]}-{b_[:4]}: {s1[0]:.1f}%/yr drop {s1[1]:.0f}% Sharpe {s1[2]:.2f} | SPY {s2[0]:.1f}% {s2[1]:.0f}% {s2[2]:.2f}")
    for lo, hi in ((0.8, 1.2), (0.6, 1.4), (0.5, 1.5)):
        e2, _ = band_rebalance(lo=lo, hi=hi)
        s1 = B1.stats_equity(e2)
        say(f"      bands {lo:.0%}/{hi:.0%}: {s1[0]:.1f}%/yr drop {s1[1]:.0f}% Sharpe {s1[2]:.2f}")
    e2 = B2.portfolio({"TQQQ": 1 / 3, "GLD": 1 / 3, "BIL": 1 / 3}, "2010-03-01")
    s1 = B1.stats_equity(e2)
    say(f"      plain yearly rebalance thirds: {s1[0]:.1f}%/yr drop {s1[1]:.0f}% Sharpe {s1[2]:.2f}")
    # 3 momentum rotation -------------------------------------------------------
    say("\n== 3 ETF momentum rotation, score 1m + 2m return (Techno Charts, US analog of the NSE ETF list)")
    for top, keep in ((2, 4), (5, 8), (2, 2)):
        eq, sw = momentum_rotation(top, keep)
        B2.inv_line(f"rNo5mcuoCaM_{top}_{keep}", f"top {top}, sell below rank {keep}, 2004-2026 ({sw} buys)", eq, B2.adj("SPY").reindex(eq.index).ffill())
    eq = B2.portfolio({t: 1 / len(UNIV) for t in UNIV}, "2004-02-01")
    B2.inv_line("rNo5mcuoCaM_ew", "equal weight all 13, yearly rebalance", eq, B2.adj("SPY").reindex(eq.index).ffill())
    # 4 Hull + CMO ---------------------------------------------------------------
    say("\n== 4 Hull Suite (9) + SMMA100 + SMA800 + CMO(200) vs EMA20, stop 2 ATR(50), half at 1R, rest 2R (TradeSmart)")
    run_set("tv-p66mHftQ_us500", "US500 M15 (video market)", ["US500Cash"], "m15", hull_cmo)
    run_set("tv-p66mHftQ", "11 markets M15", E.MARKETS, "m15", hull_cmo)
    # 5 BB + Force Index ---------------------------------------------------------
    say("\n== 5 BB(40, 2.5) breakout above EMA200, exit Force Index EMA55 < 0, stop 2 ATR, long only (Quant Tactics)")
    run_set("85aAcgxpiJU_h4c", "BTC + ETH H4", ["BTCUSD", "ETHUSD"], "h4", bb_force)
    run_set("85aAcgxpiJU_h1c", "BTC + ETH H1", ["BTCUSD", "ETHUSD"], "h1", bb_force)
    run_set("85aAcgxpiJU", "11 markets H4", E.MARKETS, "h4", bb_force)
    # 6 stack ------------------------------------------------------------------------
    say("\n== 6 EMA stack + %B + ADX + AO, fixed % exits (The Trading Muse)")
    for tf in ("m5", "m15"):
        run_set(f"Q30QN8dL6fg_orig_{tf}", f"ETH+BTC {tf.upper()} TP1%/SL2%", ["ETHUSD", "BTCUSD"], tf,
                lambda B: stack_sig(B, 0.01, 0.02, 0.01, 0.02, 2.0 if B["m"] == "ETHUSD" else None))
        run_set(f"Q30QN8dL6fg_opt_{tf}", f"ETH+BTC {tf.upper()} 'optimized' 15/8 long, 12/6 short", ["ETHUSD", "BTCUSD"], tf,
                lambda B: stack_sig(B, 0.15, 0.08, 0.12, 0.06, 2.0 if B["m"] == "ETHUSD" else None))
    # 7 UT + STC -----------------------------------------------------------------------
    say("\n== 7 UT Bot (2, 6) + Schaff Trend Cycle (80, 27, 50), stop 10-bar swing, 1.5R (TradeIQ)")
    run_set("hPWDYDSbIAw_eth", "ETH M5 (video market)", ["ETHUSD"], "m5", ut_stc)
    run_set("hPWDYDSbIAw", "ETH + 11 markets M5", ["ETHUSD"] + E.MARKETS, "m5", ut_stc)
    (OUT / "batch4_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch4_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
