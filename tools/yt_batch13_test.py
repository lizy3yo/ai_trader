"""YouTube hunt batch 13 (2026-11-26). Plan: results/yt_hunt/batch13_PLAN.md (written before testing).

  python tools/yt_batch13_test.py    -> results/yt_hunt/batch13_results.txt + batch13_results.json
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
import tools.yt_batch12_test as B12       # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS
for k, f in {"US30Cash": "research_us30.yaml", "UK100Cash": "research_uk100.yaml", "GER40Cash": "research_ger40.yaml",
             "JP225Cash": "research_jp225.yaml", "EU50Cash": "research_eu50.yaml", "FRA40Cash": "research_fra40.yaml",
             "AUS200Cash": "research_aus200.yaml"}.items():
    E.YAML.setdefault(k, f)
INDICES = ["US500Cash", "US100Cash", "US30Cash", "UK100Cash", "GER40Cash", "JP225Cash", "EU50Cash", "FRA40Cash", "AUS200Cash"]


def inv(key, label, eq, bh, bname):
    a, s = B1.stats_equity(bh), B1.stats_equity(eq)
    ok = s[2] > a[2] and s[1] > a[1] and s[0] >= a[0] - 1.0
    say(f"   {label:44s} CAGR {s[0]:6.1f}%, worst drop {s[1]:4.0f}%, Sharpe {s[2]:.2f} | {bname} {a[0]:.1f}%, {a[1]:.0f}%, {a[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"cagr": round(s[0], 2), "dd": round(s[1], 1), "sharpe": round(s[2], 2), "bh_cagr": round(a[0], 2), "bh_dd": round(a[1], 1),
                   "bh_sharpe": round(a[2], 2), "pass": bool(ok)}
    return ok


# ------------------------------------------------------------------ 1 TQQQ timing
def lev_series(t="QQQ", lev=3, fee=0.0095):
    px = B2.adj(t).dropna()
    r = px.pct_change().fillna(0.0)
    bil = B2.adj("BIL").pct_change().reindex(r.index)
    cash = bil.fillna(0.03 / 252)
    lr = lev * r - fee / 252 - (lev - 1) * cash
    return px, r, lr, cash


def switch_curve(w_signal, risk_ret, cash, cost=0.0):
    w = w_signal.shift(1).fillna(0.0)                 # decided at close t, held on t+1
    ret = w * risk_ret + (1 - w) * cash - cost * w.diff().abs().fillna(0.0)
    return (1 + ret).cumprod(), int((w.diff().abs() > 0).sum())


def vol_rule(t="QQQ", thr=0.30, look=20, cost=0.0, start="1999-12-31"):
    px, r, lr, cash = lev_series(t)
    vol = r.rolling(look).std() * np.sqrt(252)
    w = (vol < thr).astype(float)
    eq, sw = switch_curve(w, lr, cash, cost)
    eq, bh, bh3 = eq[start:], (1 + r).cumprod()[start:], (1 + lr).cumprod()[start:]
    return eq / eq.iloc[0], bh / bh.iloc[0], bh3 / bh3.iloc[0], sw


def buffer_rule(start="1999-12-31"):
    _, r, lr, cash = lev_series("QQQ")
    spy = B2.adj("SPY").reindex(r.index).ffill()
    sma = spy.rolling(200).mean()
    state, w = 0.0, []
    for p, s in zip(spy, sma):
        if np.isfinite(s):
            if p > s * 1.04:
                state = 1.0
            elif p < s * 0.96:
                state = 0.0
        w.append(state)
    eq, sw = switch_curve(pd.Series(w, index=r.index), lr, cash)
    eq = eq[start:]
    return eq / eq.iloc[0], sw


def crash_rule(drop=0.25, start="1999-12-31"):
    px, r, lr, cash = lev_series("QQQ")
    peak = px.cummax()
    state, w = 0.0, []
    for p, pk in zip(px, peak):
        if p <= pk * (1 - drop):
            state = 1.0
        elif p >= pk:
            state = 0.0
        w.append(state)
    w = pd.Series(w, index=r.index).shift(1).fillna(0.0)
    ret = w * lr + (1 - w) * r
    eq = (1 + ret).cumprod()[start:]
    return eq / eq.iloc[0]


# ------------------------------------------------------------------ 2 Santa Claus / 3 OPEX (ETF calendar)
def santa(t="SPY", cost=0.0005):
    d = B1.etf(t)
    o, c, idx = d.AOpen.to_numpy(), d.AClose.to_numpy(), d.index
    rets = []
    for y in range(idx[0].year, idx[-1].year + 1):
        s = idx.searchsorted(pd.Timestamp(y, 12, 20))
        e = idx.searchsorted(pd.Timestamp(y + 1, 1, 7), side="right") - 1
        if s < len(idx) and e < len(idx) and e > s and idx[e] <= pd.Timestamp(y + 1, 1, 7):
            rets.append((idx[s], c[e] * (1 - cost) / (o[s] * (1 + cost)) - 1))
    return rets


def midterm(t="SPY", cost=0.0005):
    d = B1.etf(t)
    c, idx = d.AClose.to_numpy(), d.index
    out = []
    for y in range(1994, idx[-1].year, 4):
        s = idx.searchsorted(pd.Timestamp(y, 9, 27))
        e = idx.searchsorted(pd.Timestamp(y + 1, 7, 18), side="right") - 1
        if e < len(idx) and idx[e].year == y + 1:
            out.append((y, c[e] * (1 - cost) / (c[s] * (1 + cost)) - 1))
    return out


def third_fridays(idx):
    out = []
    for per in pd.period_range(idx[0], idx[-1], freq="M"):
        fr = pd.date_range(per.start_time, per.end_time, freq="W-FRI")
        if len(fr) >= 3:
            f = fr[2]
            k = idx.searchsorted(f, side="right") - 1        # holiday -> previous trading day
            if k >= 0 and idx[k] >= f - pd.Timedelta(days=1):
                out.append(k)
    return out


def opex(t="SPY", mode="week", cost=0.0005):
    d = B1.etf(t)
    o, c, idx = d.AOpen.to_numpy(), d.AClose.to_numpy(), d.index
    rets = []
    for k in third_fridays(idx):
        mon = idx[k] - pd.Timedelta(days=idx[k].dayofweek)
        s = idx.searchsorted(mon)
        if s >= k:
            continue
        q = idx[k].month in (3, 6, 9, 12)
        if mode == "week":
            rets.append((idx[s], c[k] * (1 - cost) / (o[s] * (1 + cost)) - 1, q))
        elif mode == "week_fri_open":
            rets.append((idx[s], o[k] * (1 - cost) / (o[s] * (1 + cost)) - 1, q))
        else:
            rets.append((idx[k], -(c[k] / o[k] - 1) - 2 * cost, q))
    return rets


def trade_line(key, label, rets):
    r = pd.Series(rets).dropna()
    n_, mu, tt = tstat(r)
    h = len(r) // 2
    say(f"   {label:44s} {n_} trades, win {100 * (r > 0).mean():.0f}%, avg {100 * mu:+.3f}%, t {tt:+.1f}, halves "
        f"{100 * r.iloc[:h].mean():+.3f}/{100 * r.iloc[h:].mean():+.3f}%")
    B1.RES[key] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2),
                   "pass_trade": bool(tt >= 3 and r.iloc[:h].mean() > 0 and r.iloc[h:].mean() > 0)}


# ------------------------------------------------------------------ 4 BTC/ETH ratio
def btc_eth(same_close=False, cost=0.002):
    b, e = R23.load("BTCUSD", "d1"), R23.load("ETHUSD", "d1")
    B = pd.Series(b["c"], index=pd.DatetimeIndex(b["t"]).normalize()).groupby(level=0).last()
    Et = pd.Series(e["c"], index=pd.DatetimeIndex(e["t"]).normalize()).groupby(level=0).last()
    df = pd.concat({"b": B, "e": Et}, axis=1).dropna()
    ratio = df.b / df.e
    m, sd = ratio.rolling(30).mean(), ratio.rolling(30).std()
    hold, h = [], "e"
    for rt, mm, ss in zip(ratio, m, sd):
        if np.isfinite(ss):
            if rt < mm - ss:
                h = "b"
            elif rt > mm + 2 * ss:
                h = "e"
        hold.append(h)
    hold = pd.Series(hold, index=df.index)
    if not same_close:
        hold = hold.shift(1).fillna("e")
    rb, re_ = df.b.pct_change().fillna(0.0), df.e.pct_change().fillna(0.0)
    ret = np.where(hold.shift(1).fillna("e") == "b", rb, re_)
    sw = (hold != hold.shift(1)).astype(float).fillna(0.0)
    ret = pd.Series(ret, index=df.index) - cost * sw
    eq = (1 + ret).cumprod()
    start = df.index[30]
    return eq[start:] / eq[start], (1 + re_).cumprod()[start:] / (1 + re_).cumprod()[start], (1 + rb).cumprod()[start:] / (1 + rb).cumprod()[start], int(sw.sum())


# ------------------------------------------------------------------ 5 4 lower highs, buy stop at prior high, out at close
def lower_highs(B):
    o, h, l, c, sp, a = B["o"], B["h"], B["l"], B["c"], B["sp"], B["atr"]
    rows, armL, armS = [], False, False
    for k in range(6, B["n"]):
        if armL and np.isfinite(a[k - 1]):
            lvl = h[k - 1]
            if h[k] + sp[k] >= lvl:
                fp = max(lvl, o[k] + sp[k])
                rows.append({"ny": pd.Timestamp(B["t"][k]), "dir": 1, "R": (c[k] - fp) / a[k - 1], "coin": 0.0})
                armL = False
        if armS and np.isfinite(a[k - 1]):
            lvl = l[k - 1]
            if l[k] <= lvl:
                fp = min(lvl, o[k])
                rows.append({"ny": pd.Timestamp(B["t"][k]), "dir": -1, "R": (fp - c[k] - sp[k]) / a[k - 1], "coin": 0.0})
                armS = False
        if all(h[k - j] < h[k - j - 1] for j in range(4)):
            armL = True
        if all(l[k - j] > l[k - j - 1] for j in range(4)):
            armS = True
    return rows


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 13 - results (plan: results/yt_hunt/batch13_PLAN.md)\n")
    say("== 1 TQQQ timing (synthetic 3x QQQ incl. fees + financing, cash earns T-bills) (The Antifragile Investor)")
    eq, bh, bh3, sw = vol_rule()
    inv("vol_main", f"vol(20) < 30% -> 3x QQQ ({sw} switches)", eq, bh, "hold QQQ")
    say(f"      ($1 -> ${eq.iloc[-1]:,.0f}; hold QQQ ${bh.iloc[-1]:,.1f}; hold 3x QQQ ${bh3.iloc[-1]:,.1f})")
    for thr, look, cost, lab in ((0.25, 20, 0.0, "threshold 25%"), (0.35, 20, 0.0, "threshold 35%"), (0.30, 10, 0.0, "lookback 10"),
                                 (0.30, 60, 0.0, "lookback 60"), (0.30, 20, 0.002, "0.2% per switch")):
        e2, b2, _, s2 = vol_rule(thr=thr, look=look, cost=cost)
        inv(f"vol_{thr}_{look}_{cost}", f"{lab} ({s2} switches)", e2, b2, "hold QQQ")
    e2, b2, b23, s2 = vol_rule(t="SPY")
    inv("vol_spy", f"same rule on SPY / 3x SPY ({s2} switches)", e2, b2, "hold SPY")
    e2, b2, _, _ = vol_rule(start="2010-02-11")
    inv("vol_2010", "QQQ rule from 2010 (TQQQ launch)", e2, b2, "hold QQQ")
    e2, s2 = buffer_rule()
    inv("buffer", f"S&P 200-day +-4% buffer -> 3x QQQ ({s2} switches)", e2, bh, "hold QQQ")
    inv("crash", "QQQ, switch to 3x after a 25% drop", crash_rule(), bh, "hold QQQ")

    say("\n== 2 Santa Claus rally Dec 20 -> Jan 7 (TradeWaveAI)")
    for t in ("SPY", "QQQ"):
        trade_line(f"santa_{t}", f"{t}", [x for _, x in santa(t)])
    mt = midterm()
    say("   midterm-year Sep 27 -> Jul 18 (SPY, info only): " + ", ".join(f"{y} {100 * r:+.0f}%" for y, r in mt))

    say("\n== 3 OPEX week (Quantified Strategies)")
    for t in ("SPY", "QQQ"):
        for mode, lab in (("week", "Mon open -> OPEX Fri close"), ("week_fri_open", "Mon open -> OPEX Fri open"), ("short", "short OPEX Fri open -> close")):
            rr = opex(t, mode)
            trade_line(f"opex_{t}_{mode}", f"{t} {lab}", [x for _, x, _ in rr])
            if t == "SPY" and mode == "week":
                trade_line("opex_quad", "SPY quad-witching months only", [x for _, x, q in rr if q])
                d = B1.etf("SPY")
                wk = d.AClose.resample("W-FRI").last().pct_change().dropna()
                say(f"      (average SPY week {100 * wk.mean():+.3f}%)")

    say("\n== 4 BTC/ETH ratio: below mean - 1 sd -> hold BTC, above mean + 2 sd -> hold ETH (Algovibes)")
    for same in (True, False):
        eq, he, hb, sw = btc_eth(same)
        inv(f"btceth_{int(same)}", f"{'same close (video)' if same else 'next close'} ({sw} switches)", eq, he, "hold ETH")
        say(f"      vs hold BTC: {B1.stats_equity(hb)[0]:.1f}%/yr, worst drop {B1.stats_equity(hb)[1]:.0f}%")

    say("\n== 5 Four lower highs -> buy stop at the prior high, out at the close (mirror shorts) (Trading Steady)")
    for lab, mk in (("9 stock indices", INDICES), ("11 markets", MK)):
        rows = []
        for m in mk:
            B = R23.load(m, "d1")
            if B is None:
                continue
            for r in lower_highs(B):
                r.update(market=m, tf="D1")
                rows.append(r)
        df = pd.DataFrame(rows)
        B1.summarize(f"RX_{lab}", rows, f"{lab} D1 long + short (ATR units)")
        B1.summarize(f"RX_{lab}_long", [r for r in rows if r["dir"] > 0], f"{lab} D1 longs only")
    (OUT / "batch13_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch13_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
