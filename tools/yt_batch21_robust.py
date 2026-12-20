"""Batch 21 robustness for the Minervini rule (plan addendum in results/yt_hunt/batch21_PLAN.md, written before this run).

  python tools/yt_batch21_robust.py   -> results/yt_hunt/batch21_robust.txt + .json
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
import tools.yt_batch2_test as B2          # noqa: E402
import tools.yt_batch21_test as T          # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def portfolio(slots=10, cost=0.001, start="1996-01-01"):
    P = pd.read_pickle(ROOT / "data/sp500/prices.pkl", compression="gzip")
    O, H, Lo, C = (P[k].astype(float) for k in ("Open", "High", "Low", "Close"))
    sig, r12 = T.minervini(want_sig=True)
    s50 = C.rolling(50).mean().to_numpy()
    l15 = Lo.rolling(15).min().shift(1).to_numpy()
    idx = C.index
    Ov, Hv, Lv, Cv, S, R12 = O.to_numpy(), H.to_numpy(), Lo.to_numpy(), C.to_numpy(), sig.to_numpy(), r12.to_numpy()
    k0 = idx.searchsorted(pd.Timestamp(start))
    cash, pos, eq, pend_buy, pend_sell = 1.0, {}, [], [], set()
    for k in range(k0, len(idx)):
        for j in list(pend_sell):
            if j in pos and np.isfinite(Ov[k, j]):
                sh, ep, st, tg = pos.pop(j)
                cash += sh * Ov[k, j] * (1 - cost)
        pend_sell = set()
        val = cash + sum(sh * np.nan_to_num(Cv[k - 1, j]) for j, (sh, _, _, _) in pos.items())
        for j in pend_buy:
            if len(pos) >= slots:
                break
            if j in pos or not np.isfinite(Ov[k, j]):
                continue
            amt = min(val / slots, cash)
            if amt <= 1e-9:
                break
            ep = Ov[k, j]
            st = max(l15[k - 1, j], ep * 0.92)
            if not np.isfinite(st) or st >= ep:
                continue
            pos[j] = (amt / (ep * (1 + cost)), ep, st, ep + 3 * (ep - st))
            cash -= amt
        for j in list(pos):                               # intraday stop / target, then the close rule
            sh, ep, st, tg = pos[j]
            lo, hi, op = Lv[k, j], Hv[k, j], Ov[k, j]
            if not np.isfinite(lo):
                cash += sh * np.nan_to_num(Cv[k - 1, j]) * (1 - cost)
                pos.pop(j)
                continue
            if lo <= st:
                cash += sh * min(st, op) * (1 - cost)
                pos.pop(j)
            elif hi >= tg:
                cash += sh * max(tg, op) * (1 - cost)
                pos.pop(j)
            elif np.isfinite(s50[k, j]) and Cv[k, j] < s50[k, j]:
                pend_sell.add(j)
        eq.append(cash + sum(sh * (Cv[k, j] if np.isfinite(Cv[k, j]) else Ov[k, j]) for j, (sh, _, _, _) in pos.items()))
        cand = np.where(S[k] & np.isfinite(R12[k]))[0]
        pend_buy = sorted((j for j in cand if j not in pos), key=lambda j: -R12[k, j])
    eq = pd.Series(eq, index=idx[k0:])
    R = C.pct_change(fill_method=None).to_numpy()[k0:]
    first = set(pd.Series(idx[k0:]).groupby(idx[k0:].year).transform("min"))
    w, vals, v = None, [], 1.0
    for kk, dte in enumerate(idx[k0:]):
        live = np.isfinite(Cv[k0 + kk])
        if w is not None:
            w = w * (1 + np.nan_to_num(R[kk]))
            v = w.sum()
        if w is None or dte in first:
            w = np.where(live, v / live.sum(), 0.0)
        vals.append(v)
    return eq, pd.Series(vals, index=idx[k0:])


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 21 - robustness of the Minervini rule (plan addendum in results/yt_hunt/batch21_PLAN.md)\n")
    df = T.minervini()
    m = df.groupby(df.ny.dt.to_period("M")).agg(R=("R", "mean"), coin=("coin", "mean"))
    n, mu, t = tstat(m.R - m.coin)
    say(f"(a) grouped by month: {n} months, rule minus random {mu:+.3f}R per trade-month, t {t:+.1f}")
    y = df.groupby(df.ny.dt.year).agg(R=("R", "mean"), coin=("coin", "mean"), n=("R", "size"))
    beat = (y.R > y.coin)
    say(f"(b) beats random entries in {int(beat.sum())} of {len(y)} years; 2016-26: {int(beat[y.index >= 2016].sum())} of {int((y.index >= 2016).sum())}")
    say("    by year (rule / random): " + ", ".join(f"{yy} {r.R:+.2f}/{r.coin:+.2f}" for yy, r in y.iterrows()))
    B1.RES["month_t"] = round(float(t), 2)
    B1.RES["years_beat"] = f"{int(beat.sum())}/{len(y)}"
    say("(c) variants")
    for lab, kw in (("contraction 0.4", {"contr_k": 0.4}), ("contraction 0.6", {"contr_k": 0.6}), ("2R target", {"tgt_R": 2.0}),
                    ("no momentum-rank filter", {"use_rank": False})):
        d2 = T.minervini(**kw)
        T.stock_line(f"var_{lab}", lab, d2)
    say("(d) 10-slot portfolio, 10% per stock, strongest 12-month return first")
    eq, ew = portfolio()
    spy = B2.adj("SPY")
    spy = spy[(spy.index >= eq.index[0]) & (spy.index <= eq.index[-1])]
    a, b, c = B1.stats_equity(eq / eq.iloc[0]), B1.stats_equity(ew / ew.iloc[0]), B1.stats_equity(spy / spy.iloc[0])
    ok = a[2] > b[2] and a[1] > b[1] and a[0] >= b[0] - 1
    say(f"   portfolio {a[0]:.1f}%/yr, worst drop {a[1]:.0f}%, Sharpe {a[2]:.2f} | same 503 stocks equal weight {b[0]:.1f}%/yr, {b[1]:.0f}%, {b[2]:.2f}"
        f" | SPY {c[0]:.1f}%/yr, {c[1]:.0f}%, {c[2]:.2f} -> {'PASS' if ok else 'fail'} vs equal weight")
    B1.RES["portfolio"] = {"cagr": round(a[0], 2), "dd": round(a[1], 1), "sharpe": round(a[2], 2), "ew": [round(x, 2) for x in b],
                           "spy": [round(x, 2) for x in c], "pass": bool(ok)}
    for y0, y1 in (("1996", "2011"), ("2011", "2027")):
        e2, w2 = eq[(eq.index >= y0) & (eq.index < y1)], ew[(ew.index >= y0) & (ew.index < y1)]
        a2, b2 = B1.stats_equity(e2 / e2.iloc[0]), B1.stats_equity(w2 / w2.iloc[0])
        say(f"   {y0}-{int(y1) - 1}: portfolio {a2[0]:.1f}%/yr, {a2[1]:.0f}%, Sharpe {a2[2]:.2f} | equal weight {b2[0]:.1f}%/yr, {b2[1]:.0f}%, {b2[2]:.2f}")
    (OUT / "batch21_robust.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch21_robust.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
