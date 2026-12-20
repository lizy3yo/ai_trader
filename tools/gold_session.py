"""Gold by session (plan: results/GOLD_SESSION_PLAN.md).

  python tools/gold_session.py   -> results/gold_session.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import load, stats     # noqa: E402

PER = {"build": ("2017-01-01", "2023-01-01"), "check": ("2023-01-01", "2025-01-01"), "exam": ("2025-01-01", "2027-01-01")}
# name: (start hour on the previous evening or same day, start offset days, end hour, side)
WIN = {"A Asia 18-03": (18, -1, 3, 1), "B Asia+London 18-08": (18, -1, 8, 1), "C London 03-08": (3, 0, 8, 1),
       "D Asia 20-03": (20, -1, 3, 1), "E New York 08-16:55 SHORT": (8, 0, 16 + 55 / 60, -1)}


def trade(M, e, x, side, S):
    o, h, l, c, sp = M["o"], M["h"], M["l"], M["c"], M["sp"]
    if side > 0:
        px = o[e] + sp[e]
        if px - l[e:x + 1].min() >= S:
            return -1.0
        return (c[x] - px) / S
    px = o[e]
    if (h[e:x + 1] + sp[e:x + 1]).max() - px >= S:
        return -1.0
    return (px - c[x] - sp[x]) / S


def main():
    M = load("GOLD", 60)
    t = M["t"]
    tt = pd.DatetimeIndex(t)
    # daily (NY day) bars for ATR20 and the 200-day filter, known before the trade's session starts
    dd = pd.DataFrame({"h": M["h"], "l": M["l"], "c": M["c"]}, index=tt).resample("D").agg({"h": "max", "l": "min", "c": "last"}).dropna()
    pc = dd.c.shift()
    tr = np.maximum(dd.h - dd.l, np.maximum((dd.h - pc).abs(), (dd.l - pc).abs()))
    atr = tr.rolling(20).mean().shift(1)            # through the day before
    above = (dd.c > dd.c.rolling(200).mean()).shift(1)
    days = [d for d in dd.index if d.weekday() < 5 and d >= pd.Timestamp("2017-01-01")]
    rng = np.random.default_rng(7)
    L = ["GOLD BY SESSION - dollars at $10 risk a trade (1R = $10, disaster stop 1 x daily ATR)", ""]
    rows = []
    for name, (sh, off, eh, side) in WIN.items():
        R, D, F, C = [], [], [], []
        for d in days:
            start = d + pd.Timedelta(days=off) + pd.Timedelta(hours=sh)     # Monday: Sunday 18:00 open
            end = d + pd.Timedelta(hours=eh)
            e = np.searchsorted(t, np.datetime64(start))
            x = np.searchsorted(t, np.datetime64(end)) - 1
            S = atr.get(start.normalize(), np.nan)                         # ATR through the day BEFORE the start day
            if not (0 <= e < x) or not np.isfinite(S) or t[e] >= np.datetime64(end) or t[x] < np.datetime64(start):
                continue
            n = x - e
            R.append(trade(M, e, x, side, S))
            D.append(d)
            F.append(bool(above.get(start.normalize(), False)))
            # control: same length, random start within the 24h before the window's end, same side
            cs = []
            for _ in range(10):
                s0 = np.searchsorted(t, np.datetime64(end - pd.Timedelta(hours=24)))
                if x - n - s0 <= 1:
                    continue
                e2 = int(rng.integers(s0, x - n))
                cs.append(trade(M, e2, e2 + n, side, S))
            C.append(np.mean(cs) if cs else np.nan)
        T = pd.DataFrame({"date": pd.to_datetime(D), "R": R, "f": F, "ctrl": C})
        for filt in ("none", "gold > 200-day"):
            X = T if filt == "none" else T[T.f]
            out = {}
            for p, (a, z) in PER.items():
                s = X[(X.date >= a) & (X.date < z)]
                st = stats(s.R.to_numpy(float), s.date.to_numpy())
                out[p] = (len(s), s.R.mean(), st.get("td", np.nan), s.ctrl.mean())
            b, c, e = out["build"], out["check"], out["exam"]
            ok = (b[2] >= 3 and b[1] > b[3]) and (c[1] > 0 and c[2] >= 1.5 and c[1] > c[3]) and (e[1] > 0 and e[1] > e[3])
            rows.append((name, filt, ok))
            L.append(f"{name:27s} filter {filt:15s} " + " | ".join(
                f"{p} {v[0]:4d} tr ${10 * v[1]:+.2f}/tr t {v[2]:+.1f} (random hours ${10 * v[3]:+.2f})" for p, v in out.items())
                + f"  {'PASS' if ok else 'fail'}")
    L.append("")
    L.append(f"passes: {sum(r[2] for r in rows)} of {len(rows)}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/gold_session.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
