"""Batch 18 robustness (plan addendum in results/yt_hunt/batch18_PLAN.md, written before this run).

  python tools/yt_batch18_robust.py   -> results/yt_hunt/batch18_robust.txt + .json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_batch1_test as B1          # noqa: E402
import tools.yt_batch18_test as T          # noqa: E402
import tools.yt_crypto_combo as CC         # noqa: E402
import tools.video_r23_test as R23         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say


def ok3(a, b):
    return a[2] > b[2] and a[1] > b[1] and a[0] >= b[0] - 1


def show(key, label, eq, bench, blab):
    a, b = B1.stats_equity(eq / eq.iloc[0]), B1.stats_equity(bench / bench.iloc[0])
    p = ok3(a, b)
    say(f"   {label:46s} {a[0]:5.1f}%/yr {a[1]:4.0f}% Sharpe {a[2]:.2f} | {blab} {b[0]:5.1f}%/yr {b[1]:4.0f}% {b[2]:.2f} -> {'pass' if p else 'FAIL'}")
    B1.RES[key] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2), "b": [round(x, 2) for x in b], "pass": bool(p)}
    return p


# ------------------------------------------------------------------ 3 gold + bond filter
def gold_variant(bond="IEF", look=12, freq="M"):
    px = T.monthly_rets(["GLD", bond, "BIL"], "2005-01-01")
    grp = px.index.to_period(freq)
    me = px.groupby(grp).tail(1)
    per = look if freq == "M" else int(round(look * 52 / 12))
    mom = me / me.shift(per) - 1
    sw = ((mom.GLD > 0) & (mom[bond] > 0)).astype(float)
    start = mom.dropna().index[0]
    w = pd.DataFrame({"GLD": sw, bond: 0.0, "BIL": 1 - sw}).loc[start:]
    p2 = px[px.index >= start]
    return T.curve_from_weights(p2, w), p2.GLD


def part3():
    say("== 3 Gold only when gold and Treasury 12-month returns are both positive")
    res = []
    for lab, kw in (("12 months, IEF (as tested)", {}), ("6 months", {"look": 6}), ("9 months", {"look": 9}),
                    ("TLT instead of IEF", {"bond": "TLT"}), ("weekly check", {"freq": "W-FRI"})):
        eq, g = gold_variant(**kw)
        res.append(show(f"gold_{lab}", lab, eq, g, "GLD"))
    eq, g = gold_variant()
    for a0, a1 in (("2005", "2016"), ("2016", "2027")):
        m = (eq.index >= a0) & (eq.index < a1)
        res.append(show(f"gold_half_{a0}", f"half {a0}-{int(a1) - 1}", eq[m], g[m], "GLD"))
    say(f"   -> survives {sum(res)}/{len(res)} checks")


# ------------------------------------------------------------------ 4 risk parity + vol target
def rp(target=0.10, cap=2.0, win=60, extra_borrow=0.0, assets=("SPY", "TLT", "GLD"), start="2007-06-01"):
    px = T.monthly_rets(list(assets) + ["BIL"], start)
    r = px.pct_change()
    me_idx = px.groupby(px.index.to_period("M")).tail(1).index
    W = []
    for d in me_idx:
        x = r.loc[:d, list(assets)].tail(win)
        if len(x) < win:
            continue
        vol = x.std() * np.sqrt(252)
        w = (1 / vol) / (1 / vol).sum()
        pv = float(np.sqrt(w.values @ (x.cov().values * 252) @ w.values))
        k = min(cap, target / pv) if pv > 0 else 1.0
        W.append(pd.Series({**(w * k).to_dict(), "BIL": 0.0}, name=d))
    W = pd.DataFrame(W)
    borrow = r.BIL.fillna(0.0) + extra_borrow / 252
    p2 = px[px.index >= W.index[0]]
    return T.curve_from_weights(p2, W, borrow=borrow), p2.SPY


def part4():
    say("\n== 4 Risk parity SPY/TLT/GLD with a volatility target")
    res = []
    for lab, kw in (("10% target, 60d, 2x (as tested)", {}), ("8% target", {"target": 0.08}), ("12% target", {"target": 0.12}),
                    ("20-day window", {"win": 20}), ("120-day window", {"win": 120}), ("leverage cap 1.5x", {"cap": 1.5}),
                    ("borrow at T-bills + 1.5%", {"extra_borrow": 0.015}), ("no gold (SPY/TLT)", {"assets": ("SPY", "TLT")})):
        eq, spy = rp(**kw)
        res.append(show(f"rp_{lab}", lab, eq, spy, "SPY"))
    eq, spy = rp()
    for a0, a1 in (("2007", "2017"), ("2017", "2027")):
        m = (eq.index >= a0) & (eq.index < a1)
        res.append(show(f"rp_half_{a0}", f"half {a0}-{int(a1) - 1}", eq[m], spy[m], "SPY"))
    say(f"   -> survives {sum(res)}/{len(res)} checks")
    # vs the batch-3 walk-forward max-Sharpe pass (10.8%/yr, -29%, Sharpe 0.94 in batch 3, 2008-2026)
    m = eq.index >= "2008-01-01"
    a = B1.stats_equity(eq[m] / eq[m].iloc[0])
    say(f"   2008-2026 for comparison with the batch-3 max-Sharpe pass (10.8%/yr, -29%, Sharpe 0.94): {a[0]:.1f}%/yr, {a[1]:.0f}%, Sharpe {a[2]:.2f}")
    B1.RES["rp_2008"] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2)}


# ------------------------------------------------------------------ 5 crypto 4-week momentum
def mom(m, look=4, freq="W-SUN", swap=True, cost=0.001):
    d = pd.read_csv(ROOT / f"data/{m.lower()}_d1.csv", parse_dates=["time"]).set_index("time").close
    w = d.resample(freq).last().dropna() if freq != "D" else d
    per = look if freq != "D" else look * 7
    sig = (w / w.shift(per) - 1 > 0).astype(float)
    r = w.pct_change().fillna(0.0)
    pos = sig.shift(1).fillna(0.0)
    days = pd.Series(w.index, index=w.index).diff().dt.days.fillna(0.0)
    sw = 0.15 / 365 * days if swap else 0.0                       # XM long swap ~15%/yr of price (research yamls)
    dr = pos * (r - sw) - pos.diff().abs().fillna(0.0) * cost
    return (1 + dr).cumprod()[per:], (w / w.iloc[0])[per:], pos


def part5():
    say("\n== 5 Crypto 4-week momentum (long the coin when its 4-week return > 0)")
    res = []
    for m in ("BTCUSD", "ETHUSD"):
        for lab, kw in (("4 weeks + XM swap", {}), ("2 weeks", {"look": 2}), ("3 weeks", {"look": 3}), ("6 weeks", {"look": 6}),
                        ("8 weeks", {"look": 8}), ("daily check", {"freq": "D"})):
            eq, bh, _ = mom(m, **kw)
            res.append(show(f"cm_{m}_{lab}", f"{m} {lab}", eq, bh, "hold"))
        eq, bh, _ = mom(m)
        mid = eq.index[len(eq) // 2]
        for nm, sl in (("first half", eq.index < mid), ("second half", eq.index >= mid)):
            res.append(show(f"cm_{m}_{nm}", f"{m} {nm} (from {eq.index[sl][0].year})", eq[sl], bh[sl], "hold"))
    say(f"   -> survives {sum(res)}/{len(res)} checks")
    # overlap with the batch-11 Keltner pass: month-by-month correlation (BTC + ETH, equal parts)
    data = {m: R23.load(m, "h4") for m in CC.COINS}
    kel = CC.equity({m: CC.trades(B, "B") for m, B in data.items()}, data, 0.01).resample("ME").last().pct_change().dropna()
    mm = []
    for m in CC.COINS:
        eq, _, _ = mom(m)
        mm.append(eq.resample("ME").last().pct_change())
    mo = pd.concat(mm, axis=1).mean(axis=1).dropna()
    j = kel.index.intersection(mo.index)
    rho = float(np.corrcoef(kel[j], mo[j])[0, 1])
    say(f"   month-by-month correlation with the Keltner pass (BTC+ETH): {rho:+.2f} over {len(j)} months"
        f" -> {'same crypto-trend edge' if rho > 0.6 else 'different enough'}")
    B1.RES["cm_corr_keltner"] = round(rho, 2)


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 18 - robustness (plan addendum in results/yt_hunt/batch18_PLAN.md)\n")
    part3()
    part4()
    part5()
    (OUT / "batch18_robust.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch18_robust.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
