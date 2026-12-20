"""Exact S&P RSI(2) dip-buyer on 1h / 4h (and daily control), 11 markets (plan: results/RSI2_LOWER_TF_PLAN.md).

  python tools/rsi2_lower_tf.py   -> results/rsi2_lower_tf.txt
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import PERIODS, stats      # noqa: E402

MARKETS = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "GOLD", "BTCUSD", "US500Cash", "US100Cash"]
TFS = {"1h": "1h", "4h": "4h", "D1": "1D"}


def swap_per_night(e):
    v = e["swap_long_points"] * e["point"] if e["swap_mode"] == 1 else e["swap_long_points"] / e["contract_size"]
    return float(v)


def nights(t0, t1, triple, every_day):
    """17:00 NY rollovers crossed between two NY timestamps."""
    a, b = (pd.Timestamp(t0) - pd.Timedelta(hours=17)).normalize(), (pd.Timestamp(t1) - pd.Timedelta(hours=17)).normalize()
    if b <= a:
        return 0
    days = pd.date_range(a + pd.Timedelta(days=1), b, freq="D")
    n = 0
    for d in days:
        wd = (d - pd.Timedelta(days=1)).dayofweek          # weekday of the 17:00 roll
        if every_day:
            n += 1
        elif wd < 5:
            n += 3 if wd == triple else 1
    return n


def rsi(c, n=2):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def run_market(sym):
    e = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    sw = swap_per_night(e)
    triple = {3: 2, 5: 4}.get(e.get("swap_rollover3days_mt5"), 2)   # MT5 3 = Wednesday, 5 = Friday (pandas Mon=0)
    every_day = sym == "BTCUSD"
    d = pd.read_csv(ROOT / f"data/m1/{sym.lower()}_m1.csv", parse_dates=["time"])
    d = d[d.time >= "2016-10-01"].set_index("time")
    d["sp"] = d.spread.astype(float) * float(e["point"])
    ny = d.index.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York").tz_localize(None)
    out = {}
    for lab, rule in TFS.items():
        g = d.resample(rule)
        b = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last(),
                          "sp": g.sp.first(), "n": g.close.count()}).dropna()
        b = b[b.n >= (30 if lab == "1h" else 120 if lab == "4h" else 300)]
        nyb = pd.Series(ny, index=d.index).resample(rule).first().reindex(b.index)
        pc = b.c.shift(1)
        atr = pd.concat([b.h - b.l, (b.h - pc).abs(), (b.l - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
        r = rsi(b.c)
        m3 = b.c.rolling(3).mean()
        o, h, l, c, sp = (b[k].to_numpy(float) for k in ("o", "h", "l", "c", "sp"))
        A, R2, M3, T, TN = atr.to_numpy(), r.to_numpy(), m3.to_numpy(), b.index, nyb.to_numpy()
        res = {1.0: [], 2.0: []}
        for sx in (1.0, 2.0):
            i, N = 20, len(c)
            while i < N - 1:
                if not (np.isfinite(R2[i]) and np.isfinite(A[i])) or R2[i] >= 15 or A[i] <= 0:
                    i += 1
                    continue
                en = i + 1
                px = o[en] + sp[en] * sx
                dist = 3 * A[i]
                stop = px - dist
                ex, xi = None, None
                for k in range(en, min(en + 10, N)):
                    if l[k] <= stop:
                        ex, xi = (min(stop, o[k]) if k > en else stop), k
                        break
                    held = k - en + 1
                    if c[k] > M3[k] or R2[k] > 70 or held >= 10:
                        if k + 1 < N:
                            ex, xi = o[k + 1], k + 1
                        break
                if ex is None:
                    break
                tn0, tn1 = TN[en], TN[xi]
                nn = nights(tn0, tn1, triple, every_day) if pd.notna(tn0) and pd.notna(tn1) else 0
                pnl = ex - px + nn * sw
                res[sx].append((pd.Timestamp(T[en]).normalize(), pnl / dist, nn))
                i = xi
        out[lab] = {sx: pd.DataFrame(v, columns=["date", "m", "nights"]) for sx, v in res.items()}
    print(f"done {sym}", flush=True)
    return sym, out


def main():
    with Pool(6) as pool:
        allr = dict(pool.map(run_market, MARKETS))
    L = []
    for lab in TFS:
        L.append(f"== {lab}" + ("  (control)" if lab == "D1" else ""))
        for sym in MARKETS:
            t, t2 = allr[sym][lab][1.0], allr[sym][lab][2.0]
            t, t2 = t[t.date >= "2017-01-01"], t2[t2.date >= "2017-01-01"]
            if len(t) < 20:
                L.append(f"   {sym}: n {len(t)}")
                continue
            s = stats(t.m.to_numpy(float), t.date.to_numpy())
            per = {p: t[(t.date >= a) & (t.date < b)].m.mean() for p, (a, b) in PERIODS.items()}
            months = t.date.dt.to_period("M").nunique()
            ok = all(np.isfinite(v) and v > 0 for v in per.values()) and s["td"] >= 3 and t2.m.mean() > 0
            L.append(f"   {sym:10s} {s['n']:5d} trades ({s['n'] / months:4.1f}/month) win {100 * s['win']:3.0f}% avg {s['avg']:+.3f}R "
                     f"t {s['td']:+5.1f} | build {per['build']:+.3f} check {per['check']:+.3f} exam {per['exam']:+.3f} | "
                     f"double spread {t2.m.mean():+.3f} | swap nights/trade {t.nights.mean():.1f} -> {'PASS' if ok else 'fail'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/rsi2_lower_tf.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
