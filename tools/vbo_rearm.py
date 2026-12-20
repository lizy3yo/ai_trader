"""Volatility breakout with re-arm after a stop (plan: results/VBO_REARM_PLAN.md, written before any result).

  python tools/vbo_rearm.py   -> results/daytrade/vbo_rearm.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.vbo_multi as V                        # noqa: E402
from tools.scalp_search import PERIODS, stats      # noqa: E402


def run(days, unit, prev, k=0.5, max_n=3, spread_x=1.0, bot_fill=False):
    out = []
    for n, x in enumerate(days):
        if not (np.isfinite(unit[n]) and np.isfinite(prev[n])) or unit[n] <= 0:
            continue
        sp, o0, N = x["sp"] * spread_x, x["o"][0], len(x["o"])
        bl, sl = o0 + k * prev[n], o0 - k * prev[n]
        start, num = 0, 0
        while num < max_n and start < N:
            hl = np.flatnonzero(x["h"][start:] + sp[start:] >= bl)
            hs = np.flatnonzero(x["l"][start:] <= sl)
            jl = hl[0] + start if len(hl) else 10 ** 9
            js = hs[0] + start if len(hs) else 10 ** 9
            if jl == js:
                break
            d, j = (1, jl) if jl < js else (-1, js)
            if bot_fill:
                j += 1
                if j >= N:
                    break
                px = x["o"][j] + (sp[j] if d > 0 else 0.0)
            else:
                px = max(bl, x["o"][j] + sp[j]) if d > 0 else min(sl, x["o"][j])
            stop = max(px - 2 * unit[n], o0) if d > 0 else min(px + 2 * unit[n], o0 + sp[j])
            dist = abs(px - stop)
            if dist <= 0:
                break
            pnl, ex = None, N
            for i in range(j + 1, N):
                if d > 0 and x["l"][i] <= stop:
                    pnl, ex = min(stop, x["o"][i]) - px, i
                    break
                if d < 0 and x["h"][i] + sp[i] >= stop:
                    pnl, ex = px - max(stop, x["o"][i] + sp[i]), i
                    break
            if pnl is None:
                pnl = (x["c"][-1] + (sp[-1] if d < 0 else 0.0) - px) * d
            num += 1
            out.append((x["date"], d, num, pnl / dist))
            if ex >= N:
                break
            start = ex + 1
    t = pd.DataFrame(out, columns=["date", "dir", "num", "m"])
    return t[t.date >= "2017-01-01"].reset_index(drop=True)


def cut(t, p):
    a, b = PERIODS[p]
    return t[(t.date >= a) & (t.date < b)]


def fmt(t):
    s = stats(t.m.to_numpy(float), t.date.to_numpy()) if len(t) else {"n": 0}
    if s.get("n", 0) < 20:
        return f"n {s.get('n', 0)}", s
    return f"n {s['n']} avg {s['avg']:+.3f} t {s['td']:+.1f}", s


def main():
    L = []
    for sym in ("US100Cash", "US500Cash"):
        days, unit, prev, _ = V.load(sym)
        t = run(days, unit, prev)
        ex = t[t.num > 1]
        nf = run(days, unit, prev, bot_fill=True)
        ds = run(days, unit, prev, spread_x=2.0)
        months = t.date.dt.to_period("M").nunique()
        L.append(f"{sym}: all trades {len(t)} ({len(t) / months:.1f}/month), first trades {int((t.num == 1).sum())}, "
                 f"extra trades {len(ex)} ({len(ex) / months:.1f}/month)")
        for lab, sub in (("first trade", t[t.num == 1]), ("2nd trade", t[t.num == 2]), ("3rd trade", t[t.num == 3]),
                         ("extra (2nd+3rd)", ex), ("all", t)):
            parts = []
            for p in PERIODS:
                f, _ = fmt(cut(sub, p))
                parts.append(f"{p} {f}")
            L.append(f"   {lab}: " + " | ".join(parts))
        sb = fmt(cut(ex, "build"))[1]
        sc, se = fmt(cut(ex, "check"))[1], fmt(cut(ex, "exam"))[1]
        nfx, dsx = nf[nf.num > 1].m.mean(), ds[ds.num > 1].m.mean()
        g = (sb.get("avg", -1) > 0 and sb.get("td", 0) >= 2 and sc.get("avg", -1) > 0 and se.get("avg", -1) > 0
             and nfx > 0 and dsx > 0)
        L.append(f"   extra trades: next-minute fill {nfx:+.3f} | double spread {dsx:+.3f} -> {'PASS' if g else 'FAIL'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/vbo_rearm.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
