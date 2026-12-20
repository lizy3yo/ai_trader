"""Rayner Teo / Nick Radge Bollinger 200/4 breakout on today's S&P 500 members (plan: batch7_PLAN.md addendum).

  python tools/yt_rayner_sp500.py   -> results/yt_hunt/rayner_sp500.txt + .json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch2_test as B2         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
P = pd.read_pickle(ROOT / "data/sp500/prices.pkl", compression="gzip")


def run(cost=0.001, slots=10, regime_on=True, start="1995-01-01", ent_sd=4.0, ex_sd=0.5, n=200):
    C, O = P["Close"].astype(float), P["Open"].astype(float)
    mid = C.rolling(n, min_periods=n).mean()
    sd = C.rolling(n, min_periods=n).std(ddof=0)
    ent = (C > mid + ent_sd * sd).to_numpy()
    ext = (C < mid - ex_sd * sd).to_numpy()
    roc = (C / C.shift(300) - 1).to_numpy()
    spy = B2.adj("SPY").reindex(C.index).ffill()
    reg = (spy > spy.rolling(300).mean()).to_numpy() if regime_on else np.ones(len(C), bool)
    idx = C.index
    k0 = idx.searchsorted(pd.Timestamp(start))
    Cv, Ov = C.to_numpy(), O.to_numpy()
    cash, pos, eq, trades = 1.0, {}, [], []
    pend_buy, pend_sell = [], []
    for k in range(k0, len(idx)):
        for j in pend_sell:
            if j in pos and np.isfinite(Ov[k, j]):
                sh, ep, edt = pos.pop(j)
                cash += sh * Ov[k, j] * (1 - cost)
                trades.append({"ny": edt, "R": Ov[k, j] * (1 - cost) / (ep * (1 + cost)) - 1, "days": (idx[k] - edt).days})
        val = cash + sum(sh * np.nan_to_num(Cv[k - 1, j]) for j, (sh, _, _) in pos.items())
        for j in pend_buy:
            if len(pos) >= slots:
                break
            if j in pos or not np.isfinite(Ov[k, j]):
                continue
            amt = min(val / slots, cash)
            if amt <= 1e-9:
                break
            pos[j] = (amt / (Ov[k, j] * (1 + cost)), Ov[k, j], idx[k])
            cash -= amt
        mv = sum(sh * (Cv[k, j] if np.isfinite(Cv[k, j]) else Ov[k, j]) for j, (sh, _, _) in pos.items())
        eq.append(cash + mv)
        pend_sell = [j for j in pos if ext[k, j]]
        pend_buy = []
        if reg[k]:
            cand = np.where(ent[k] & np.isfinite(roc[k]))[0]
            pend_buy = sorted((j for j in cand if j not in pos), key=lambda j: -roc[k, j])
    eq = pd.Series(eq, index=idx[k0:])
    # benchmark: equal weight of the same stocks, yearly rebalance
    R = C.pct_change(fill_method=None).to_numpy()[k0:]
    first = set(pd.Series(idx[k0:]).groupby(idx[k0:].year).transform("min"))
    w, vals, v = None, [], 1.0
    for kk, dte in enumerate(idx[k0:]):
        live = np.isfinite(Cv[k0 + kk])
        if w is not None:
            w = w * (1 + np.nan_to_num(R[kk]))
            v = w.sum()
        if w is None or dte in first:
            tw = np.where(live, v / live.sum(), 0.0)
            v -= cost * (np.abs(tw - w).sum() if w is not None else v)
            w = np.where(live, v / live.sum(), 0.0)
        vals.append(v)
    ew = pd.Series(vals, index=idx[k0:])
    spyeq = (spy / spy.iloc[k0]).iloc[k0:]
    return eq, ew, spyeq, pd.DataFrame(trades)


def line(key, label, eq, bh, bname):
    a, b = B1.stats_equity(bh), B1.stats_equity(eq)
    ok = b[2] > a[2] and b[1] > a[1] and b[0] >= a[0] - 1.0
    say(f"   {label}: CAGR {b[0]:.1f}%, worst drop {b[1]:.0f}%, Sharpe {b[2]:.2f} | {bname} {a[0]:.1f}%, {a[1]:.0f}%, {a[2]:.2f} -> {'PASS' if ok else 'fail'}")
    B1.RES[key] = {"cagr": round(b[0], 2), "dd": round(b[1], 1), "sharpe": round(b[2], 2), "bh_cagr": round(a[0], 2),
                   "bh_dd": round(a[1], 1), "bh_sharpe": round(a[2], 2), "pass": bool(ok)}
    return ok


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("RAYNER TEO / RADGE BOLLINGER 200/4 BREAKOUT on today's 503 S&P 500 members (survivorship bias!)\n")
    eq, ew, spy, tr = run()
    ok = line("main_ew", "1995-2026 vs equal-weight hold of the same 503", eq, ew, "EW-503")
    line("main_spy", "1995-2026 vs SPY", eq, spy, "SPY")
    n_, mu, tt = tstat(tr.R)
    say(f"      {n_} trades, win {100 * (tr.R > 0).mean():.0f}%, avg {100 * mu:+.1f}% per trade, t {tt:+.1f}, avg hold {tr.days.mean():.0f} days")
    say(f"      video (Russell 1000 1995-2021): 13.9%/yr, 56% win, avg win 32% / loss 10%, max drop ~38%")
    for a_, b_, lab in (("1995-01-01", "2010-12-31", "1995-2010"), ("2011-01-01", "2026-12-31", "2011-2026")):
        e, w = eq[a_:b_], ew[a_:b_]
        line(f"half_{lab}", f"{lab} only", e / e.iloc[0], w / w.iloc[0], "EW-503")
    say("\n== checks")
    for key, lab, kw in (("cost2", "costs x2 (20 bp/side)", {"cost": 0.002}), ("s5", "5 slots", {"slots": 5}),
                         ("s20", "20 slots", {"slots": 20}), ("noreg", "no index filter", {"regime_on": False}),
                         ("y2000", "start 2000", {"start": "2000-01-01"})):
        e, w, _, t2 = run(**kw)
        line(key, lab, e, w, "EW-503")
    (OUT / "rayner_sp500.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "rayner_sp500.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
