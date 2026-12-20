"""Hunt batch 4 robustness checks (pre-registered in results/yt_hunt/batch4_PLAN.md).

  python tools/yt_batch4_robust.py   -> results/yt_hunt/batch4_robust.txt + batch4_robust.json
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
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch2_test as B2         # noqa: E402
import tools.yt_batch4_test as T          # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def noise_line(key, label, m, **kw):
    tr, ret, lev, cc = T.noise_area(m, **kw)
    n_, mu, tt = tstat(tr.pct)
    s = tr.sort_values("ny").pct.to_numpy()
    h1, h2 = s[:len(s) // 2].mean(), s[len(s) // 2:].mean()
    a, b = T.eq_stats(ret), T.eq_stats(lev)
    say(f"   {label:40s} {n_:5d} trades, avg {100 * mu:+.3f}%, t {tt:+.1f}, halves {100 * h1:+.3f}/{100 * h2:+.3f}"
        f" | {a[0]:5.1f}%/yr drop {a[1]:4.0f}% Sharpe {a[2]:.2f} | sized {b[0]:5.1f}%/yr drop {b[1]:4.0f}% Sharpe {b[2]:.2f}")
    B1.RES[key] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 4), "t": round(float(tt), 2),
                   "cagr": round(a[0], 1), "dd": round(a[1], 1), "sharpe": round(a[2], 2), "lev_cagr": round(b[0], 1),
                   "lev_dd": round(b[1], 1), "lev_sharpe": round(b[2], 2)}
    return tr, ret


def resample_B(B, rule):
    x = pd.DataFrame({"o": B["o"], "h": B["h"], "l": B["l"], "c": B["c"], "sp": B["sp"], "v": B["v"]},
                     index=pd.DatetimeIndex(B["t"]))
    g = x.resample(rule, label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "sp": "max", "v": "sum"}).dropna()
    o, h, l, c = (g[k].to_numpy(float) for k in "ohlc")
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    day = g.index.normalize().to_numpy()
    return {"m": B["m"], "t": g.index.to_numpy(), "o": o, "h": h, "l": l, "c": c, "sp": g.sp.to_numpy(), "v": g.v.to_numpy(),
            "atr": pd.Series(tr).rolling(14).mean().to_numpy(),
            "ema200": pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy(),
            "ema50": pd.Series(c).ewm(span=50, adjust=False).mean().to_numpy(), "day": day,
            "dayi": day.astype("datetime64[D]").astype(np.int64), "C": B["C"], "n": len(g)}


def bb_rows(B, tf="H4", **kw):
    sig, ex = T.bb_force(B, **kw)
    rows = L.run_market(B, sig, lambda d: ex)
    for r in rows:
        r["market"], r["tf"] = B["m"], tf
    return rows


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 4 - robustness (plan: results/yt_hunt/batch4_PLAN.md)\n")
    # 1 noise area --------------------------------------------------------------
    say("== 1 Noise area, fixed VWAP exit (M30 2018-05 -> 2026-11 unless noted)")
    for m in ("US100Cash", "US500Cash"):
        say(f"  {m}")
        tr, ret = noise_line(f"na_{m}_vwap", "VWAP trail (paper rule)", m)
        say("      by year %: " + " ".join(f"{y}:{100 * v:+.0f}" for y, v in ret.groupby(ret.index.year).sum().items()))
        noise_line(f"na_{m}_band", "band only (no VWAP)", m, use_vwap=False)
        noise_line(f"na_{m}_sp2", "VWAP, spread x2", m, sp_mult=2.0)
        noise_line(f"na_{m}_l10", "VWAP, sigma 10 days", m, look=10)
        noise_line(f"na_{m}_l20", "VWAP, sigma 20 days", m, look=20)
        noise_line(f"na_{m}_hour", "VWAP, hourly checks", m, step=2)
        noise_line(f"na_{m}_long", "VWAP, long only", m, side=1)
        noise_line(f"na_{m}_short", "VWAP, short only", m, side=-1)
        noise_line(f"na_{m}_m15", "VWAP, 15-min checks (2022-08+)", m, tf="m15")
        noise_line(f"na_{m}_m15h", "VWAP, M15 data 30-min checks (2022-08+)", m, tf="m15", step=2)
    # 3 momentum ------------------------------------------------------------------
    say("\n== 3 Momentum rotation robustness (13 ETFs; CAGR/worst drop (Sharpe))")
    spy = B2.adj("SPY")
    ew = B2.portfolio({t: 1 / len(T.UNIV) for t in T.UNIV}, "2004-02-01")
    cases = {"top5 keep8": dict(top=5, keep=8), "top5 keep8 1 day late": dict(top=5, keep=8, lag=1),
             "top3 keep6": dict(top=3, keep=6), "top4 keep7": dict(top=4, keep=7), "top6 keep9": dict(top=6, keep=9),
             "top2 keep4": dict(top=2, keep=4)}
    for lab, kw in cases.items():
        eq, _ = T.momentum_rotation(**kw)
        parts = []
        for a_, b_ in (("2004-02-01", "2015-01-01"), ("2015-01-01", "2027-01-01")):
            x = eq[(eq.index >= a_) & (eq.index < b_)]
            e = ew[(ew.index >= a_) & (ew.index < b_)]
            y = spy.reindex(x.index).ffill()
            sx, se, sy = B1.stats_equity(x), B1.stats_equity(e), B1.stats_equity(y)
            parts.append(f"{a_[:4]}-{int(b_[:4]) - 1}: {sx[0]:.1f}%/{sx[1]:.0f}% ({sx[2]:.2f}) vs EW {se[0]:.1f}%/{se[1]:.0f}% ({se[2]:.2f})"
                         f" vs SPY {sy[0]:.1f}%/{sy[1]:.0f}% ({sy[2]:.2f})")
        say(f"   {lab:22s} " + " | ".join(parts))
        B1.RES[f"mom_{lab}"] = parts
    # 5 BB + Force Index -------------------------------------------------------------
    say("\n== 5 BB(40, 2.5) + Force Index, long only")
    data = {m: R23.load(m, "h4") for m in ("BTCUSD", "ETHUSD")}
    base = []
    for m, B in data.items():
        rows = bb_rows(B)
        df = pd.DataFrame(rows)
        base += rows
        n_, mu, tt = tstat(df.R)
        g = df.groupby(df.ny.dt.year).R
        say(f"   {m} H4: {n_} trades, win {100 * (df.R > 0).mean():.0f}%, avg {mu:+.3f}R, t {tt:+.1f}; by year avg R (trades): "
            + " ".join(f"{y}:{v:+.1f}({c})" for (y, v), c in zip(g.mean().items(), g.size())))
    for lab, kw in {"stop 1.5 ATR": dict(stop_mult=1.5), "stop 3 ATR": dict(stop_mult=3.0),
                    "no EMA200 filter": dict(use_ema=False), "fill one bar late": dict(delay=1)}.items():
        rows = sum((bb_rows(B, **kw) for B in data.values()), [])
        B1.summarize(f"bb_{lab}", rows, f"BTC+ETH H4 {lab}")
    rows = []
    for B in data.values():
        Bx = dict(B)
        Bx["sp"] = B["sp"] * 2
        rows += bb_rows(Bx)
    B1.summarize("bb_sp2", rows, "BTC+ETH H4 spread x2")
    rows = sum((bb_rows(resample_B(B, "8h"), tf="8h") for B in data.values()), [])
    B1.summarize("bb_8h", rows, "BTC+ETH 8h (video's best timeframe)")
    # random long entries above EMA200, same exits, same count per market
    rng = np.random.default_rng(7)
    real = pd.DataFrame(base)
    pre = {}
    for m, B in data.items():
        sig, ex = T.bb_force(B)
        idx = np.arange(B["n"])
        ok = np.flatnonzero((B["c"] > B["ema200"]) & np.isfinite(B["atr"]) & (idx >= 210) & (idx < B["n"] - 1))
        pre[m] = (B, ex, ok, len(sig))
    means = []
    for _ in range(200):
        rr = []
        for m, (B, ex, ok, k) in pre.items():
            pick = np.sort(rng.choice(ok, size=k, replace=False))
            sig = [(i, 1, B["c"][i] - 2 * B["atr"][i], [], {}) for i in pick]
            rr += [r["R"] for r in L.run_market(B, sig, lambda d, e=ex: e)]
        means.append(np.mean(rr))
    means = np.array(means)
    say(f"   random long entries above EMA200, same exits (200 draws): avg {means.mean():+.3f}R"
        f" (95% range {np.percentile(means, 2.5):+.3f} .. {np.percentile(means, 97.5):+.3f}) vs rule {real.R.mean():+.3f}R"
        f" -> rule beats {100 * (means < real.R.mean()).mean():.0f}% of draws")
    B1.RES["bb_random"] = {"mean": round(float(means.mean()), 3), "p975": round(float(np.percentile(means, 97.5)), 3),
                           "rule": round(float(real.R.mean()), 3)}
    (OUT / "batch4_robust.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch4_robust.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
