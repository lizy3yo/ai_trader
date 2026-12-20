"""Round 10: risk overlays on the in-scope bots (gold trend, BTC / ETH Keltner). Plan: results/ROUND10_PLAN.md
    python tools/round10.py -> results/round10/results.txt
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import intraday_r6 as R6  # noqa: E402

OUT = ROOT / "results/round10"
BOTS = {"GOLD": "config", "BTCUSD": "config_btc_keltner", "ETHUSD": "config_eth_keltner"}
PERS = {"2017-22": ("2017-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-12-01")}


def trades():
    out = []
    for sym, stem in BOTS.items():
        t = pd.read_csv(ROOT / f"data/backtests/{stem}.csv", parse_dates=["open_time", "close_time"])
        t = t[(t["mode"] == "backtest") & (t.risk_amount > 0) & (t.open_time >= "2016-01-01")]
        out.append(pd.DataFrame({"sym": sym, "open": t.open_time, "close": t.close_time, "R": t.pnl / t.risk_amount}))
    return pd.concat(out).sort_values("open").reset_index(drop=True)


def vol_scale(sym):
    M = R6.load_min(sym)
    s = pd.Series(M["c"], index=pd.DatetimeIndex(M["t"])).resample("1D").last().dropna()
    v = np.log(s).diff().rolling(20).std()
    ref = v.rolling(250, min_periods=120).median()
    return (ref / v).clip(0.5, 2.0).shift(1)          # known before the day starts


def weights(T):
    w = {k: np.ones(len(T)) for k in ("BASE", "O1_vol_target", "O2_equity_curve", "O3_inverse_vol")}
    vs = {s: vol_scale(s) for s in BOTS}
    for i, r in T.iterrows():
        x = vs[r.sym].asof(r.open.normalize())
        w["O1_vol_target"][i] = x if np.isfinite(x) else 1.0
        prior = T[(T.sym == r.sym) & (T.close < r.open)]
        if len(prior) >= 20:
            cum = prior.R.cumsum()
            w["O2_equity_curve"][i] = 1.0 if cum.iloc[-1] >= cum.iloc[-20:].mean() else 0.0
        sds = {}
        for s in BOTS:
            p = T[(T.sym == s) & (T.close < r.open)].R.tail(30)
            sds[s] = p.std() if len(p) >= 10 and p.std() > 0 else np.nan
        if all(np.isfinite(v) for v in sds.values()):
            inv = {s: 1 / v for s, v in sds.items()}
            w["O3_inverse_vol"][i] = inv[r.sym] / np.mean(list(inv.values()))
    return w


def brake(T):
    """O4: half risk while the portfolio (fixed $33 trades, closed P&L) is > $165 below its peak."""
    ev = sorted([(r.close, i) for i, r in T.iterrows()])
    w = np.ones(len(T))
    eq, peak, closed = 0.0, 0.0, set()
    order = T.sort_values("open").index
    j = 0
    for i in order:
        while j < len(ev) and ev[j][0] < T.at[i, "open"]:
            k = ev[j][1]
            eq += T.at[k, "R"] * 33 * w[k]
            peak = max(peak, eq)
            j += 1
        w[i] = 0.5 if peak - eq > 165 else 1.0
    return w


def stats(T, w, a, b):
    m = (T.close >= a) & (T.close < b)
    s = pd.Series((T.R * 33 * w)[m].to_numpy(), index=pd.DatetimeIndex(T.close[m]))
    idx = pd.period_range(pd.Timestamp(a).to_period("M"), min(pd.Timestamp(b) - pd.Timedelta(days=1), pd.Timestamp("2026-11-30")).to_period("M"), freq="M")
    mo = s.groupby(s.index.to_period("M")).sum().reindex(idx, fill_value=0.0)
    eq = s.groupby(s.index.normalize()).sum().sort_index().cumsum()
    dd = float((eq - np.maximum(eq.cummax(), 0)).min())
    return mo.mean(), mo.mean() / mo.std() * np.sqrt(12), dd


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    T = trades()
    W = weights(T)
    W["O4_drawdown_brake"] = brake(T)
    L = ["ROUND 10 - risk overlays on gold trend + BTC / ETH Keltner (3-bot portfolio, $33 base risk)", f"Run {time.strftime('%Y-%m-%d %H:%M')}", ""]
    base = {p: stats(T, W["BASE"], *ab) for p, ab in PERS.items()}
    for p, (bm, bs, bd) in base.items():
        L.append(f"BASE     {p}: ${bm:6.1f}/month  Sharpe {bs:4.2f}  worst drop ${bd:6.0f}")
    verdict = {}
    for k in ("O1_vol_target", "O2_equity_curve", "O3_inverse_vol", "O4_drawdown_brake"):
        ok_bc = True
        lines = []
        for p, ab in PERS.items():
            m, s, d = stats(T, W[k], *ab)
            bm, bs, bd = base[p]
            at = m * bd / d if d < 0 else np.nan
            good = s > bs and at > bm
            if p != "2025-26":
                ok_bc &= good
            lines.append((p, m, s, d, at, good))
        verdict[k] = ok_bc and lines[2][5]
        L.append("")
        for (p, m, s, d, at, good) in lines:
            if p == "2025-26" and not ok_bc:
                L.append(f"{k:17} {p}: not shown (failed earlier periods)")
                continue
            L.append(f"{k:17} {p}: ${m:6.1f}/month  Sharpe {s:4.2f}  worst drop ${d:6.0f}  at the base's drop ${at:6.1f}/month -> {'better' if good else 'not better'}")
        L.append(f"{k:17} verdict: {'PASS' if verdict[k] else 'FAIL'}  (avg size {np.mean(W[k]):.2f}x)")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
