"""Re-measure ORB-all-day and noise-area day trades against their real stops
(plan: results/DAYTRADE_REMEASURE_PLAN.md, written before any result).  -> results/daytrade/remeasure.txt"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.vbo_multi as V                       # noqa: E402
from tools.scalp_search import PERIODS, stats      # noqa: E402

V.SESS["GOLD"] = ("America/New_York", "08:20", "13:25")


def load(sym):
    days, unit, prev, econ = V.load(sym)
    # noise sigma per minute offset
    L = max(len(x["o"]) for x in days)
    mv = np.full((len(days), L), np.nan)
    for k, x in enumerate(days):
        m = np.abs(x["c"] / x["o"][0] - 1)
        mv[k, :len(m)] = m
    sigma = pd.DataFrame(mv).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    return days, unit, sigma


def orb(days, unit, rmin, spread_x=1.0, delay=0):
    out = []
    for n, x in enumerate(days):
        if not np.isfinite(unit[n]) or unit[n] <= 0 or len(x["o"]) <= rmin + 5:
            continue
        sp = x["sp"] * spread_x
        rh, rl = x["h"][:rmin].max(), x["l"][:rmin].min()
        for k in range(rmin - 1 + 5, len(x["o"]) - 1, 5):          # 5-minute closes after the range
            ck = x["c"][k]
            if ck > rh or ck < rl:
                d = 1 if ck > rh else -1
                e = k + 1 + delay
                if e >= len(x["o"]):
                    break
                px = x["o"][e] + (sp[e] if d > 0 else 0.0)
                stop = rl if d > 0 else rh + sp[e]
                stop = max(stop, px - 2 * unit[n]) if d > 0 else min(stop, px + 2 * unit[n])
                dist = (px - stop) * d
                if dist <= 0:
                    break
                pnl = None
                for i in range(e, len(x["o"])):
                    if d > 0 and x["l"][i] <= stop:
                        pnl = min(stop, x["o"][i]) - px if i > e else stop - px
                        break
                    if d < 0 and x["h"][i] + sp[i] >= stop:
                        pnl = px - max(stop, x["o"][i] + sp[i]) if i > e else px - stop
                        break
                if pnl is None:
                    pnl = (x["c"][-1] + (sp[-1] if d < 0 else 0.0) - px) * d
                out.append((x["date"], d, pnl / dist))
                break
    return pd.DataFrame(out, columns=["date", "dir", "m"])


def noise(days, unit, sigma, step, mult, spread_x=1.0, delay=0):
    out = []
    for n, x in enumerate(days):
        if not np.isfinite(unit[n]) or unit[n] <= 0:
            continue
        sp = x["sp"] * spread_x
        o0, c = x["o"][0], x["c"]
        tp = (x["h"] + x["l"] + c) / 3
        vw = np.cumsum(tp) / np.arange(1, len(c) + 1)
        last = len(c) - 1
        pos, ent, risk, trail = 0, None, None, None
        for k in range(step - 1, last, step):
            sg = sigma[n][k] if k < sigma.shape[1] else np.nan
            if not np.isfinite(sg):
                continue
            up, lo = o0 * (1 + mult * sg), o0 * (1 - mult * sg)
            px = c[k]
            if pos:
                lvl = max(up, vw[k]) if pos > 0 else min(lo, vw[k])
                if (pos > 0 and px < lvl) or (pos < 0 and px > lvl):
                    e = min(k + 1 + delay, last)
                    ex = x["o"][e] + (sp[e] if pos < 0 else 0.0)
                    out.append((x["date"], pos, (ex - ent) * pos / risk))
                    pos = 0
                    continue
            if pos == 0 and (px > up or px < lo):
                pos = 1 if px > up else -1
                e = min(k + 1 + delay, last)
                ent = x["o"][e] + (sp[e] if pos > 0 else 0.0)
                lvl = max(up, vw[k]) if pos > 0 else min(lo, vw[k])
                risk = max(abs(ent - lvl), 0.1 * 2 * unit[n])
        if pos:
            ex = c[last] + (sp[last] if pos < 0 else 0.0)
            out.append((x["date"], pos, (ex - ent) * pos / risk))
    t = pd.DataFrame(out, columns=["date", "dir", "m"])
    return t.groupby("date").agg(dir=("dir", "first"), m=("m", "sum")).reset_index() if len(t) else t


def per(t):
    return {p: t[(t.date >= a) & (t.date < b)] for p, (a, b) in PERIODS.items()}


def main():
    L = []
    vbo = {}
    for sym in ("US100Cash", "US500Cash", "GOLD"):
        days, unit, sigma = load(sym)
        if sym != "GOLD":
            vb = V.run(days, unit, np.r_[np.nan, [x["h"].max() - x["l"].min() for x in days][:-1]])
            vbo[sym] = vb.set_index("date").m
        cands = [("orb_allday", f"{r}m", lambda s=1.0, d=0, r=r: orb(days, unit, r, s, d)) for r in (15, 30, 60)]
        cands += [("noise_area", f"{st}m x{mu}", lambda s=1.0, d=0, st=st, mu=mu: noise(days, unit, sigma, st, mu, s, d))
                  for st in (30, 15) for mu in (1.0, 1.25)]
        for fam in ("orb_allday", "noise_area"):
            best, bt, rows = None, -9, []
            for f_, par, fn in cands:
                if f_ != fam:
                    continue
                t = fn()
                t = t[t.date >= "2017-01-01"]
                b = per(t)["build"]
                sb = stats(b.m.to_numpy(), b.date.to_numpy())
                rows.append((par, sb.get("avg", np.nan), sb.get("td", np.nan)))
                if sb.get("td", -9) > bt:
                    best, bt = (par, fn, t), sb["td"]
            L.append(f"{sym} {fam} BUILD 2017-22 settings: " + ", ".join(f"{p} {a:+.3f} (t {tt:+.1f})" for p, a, tt in rows))
            par, fn, t = best
            P = per(t)
            s = {k: stats(v.m.to_numpy(), v.date.to_numpy()) for k, v in P.items()}
            nf = fn(1.0, 1)
            nf = nf[nf.date >= "2017-01-01"].m.mean()
            dsp = fn(2.0, 0)
            dsp = dsp[dsp.date >= "2017-01-01"].m.mean()
            corr = np.nan
            if sym in vbo:
                j = pd.concat([t.set_index("date").m.rename("a"), vbo[sym].rename("b")], axis=1).fillna(0)
                corr = j.a.corr(j.b)
            ok = (s["build"].get("td", 0) >= 3 and s["check"].get("avg", -1) > 0 and s["exam"].get("avg", -1) > 0
                  and nf > 0 and dsp > 0 and (np.isnan(corr) or corr < 0.7))
            L.append(f"   CHOSEN {par}: build {s['build'].get('avg', np.nan):+.3f} (t {s['build'].get('td', np.nan):+.1f}) | check "
                     f"{s['check'].get('avg', np.nan):+.3f} (t {s['check'].get('td', np.nan):+.1f}) | exam {s['exam'].get('avg', np.nan):+.3f} "
                     f"(t {s['exam'].get('td', np.nan):+.1f}, months up {100 * s['exam'].get('mo_pos', 0):.0f}%) | next-minute fill {nf:+.3f} | "
                     f"double spread {dsp:+.3f} | corr with the breakout {corr:+.2f} -> {'JOINS' if ok else 'out'}")
    txt = "\n".join(L)
    print(txt)
    (ROOT / "results/daytrade/remeasure.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
