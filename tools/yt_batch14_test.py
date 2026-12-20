"""YouTube hunt batch 14 (2026-11-26). Plan: results/yt_hunt/batch14_PLAN.md (written before testing).

  python tools/yt_batch14_test.py    -> results/yt_hunt/batch14_results.txt + batch14_results.json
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
import tools.yt_batch12_robust as B12R    # noqa: E402

R23.TFMIN.setdefault("m1", 1)
OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def cal_line(key, label, trades, c, length, cost=0.0005, rng=np.random.default_rng(14)):
    """trades: list of (entry_index, exit_index); random baseline = same count of random windows of the same length."""
    r = np.array([c[j] * (1 - cost) / (c[i] * (1 + cost)) - 1 for i, j in trades])
    n_, mu, tt = tstat(r)
    h = len(r) // 2
    ok = np.arange(0, len(c) - length - 1)
    means = np.array([np.mean(c[(p := rng.choice(ok, len(r), replace=False)) + length] * (1 - cost) / (c[p] * (1 + cost)) - 1) for _ in range(2000)])
    beat = 100 * (means < mu).mean()
    passed = tt >= 3 and r[:h].mean() > 0 and r[h:].mean() > 0 and beat >= 95
    say(f"   {label:40s} {n_} trades, win {100 * (r > 0).mean():.0f}%, avg {100 * mu:+.3f}%, t {tt:+.1f}, halves {100 * r[:h].mean():+.2f}/{100 * r[h:].mean():+.2f}%"
        f" | random {length}-day windows {100 * means.mean():+.3f}% -> beats {beat:.0f}% -> {'PASS' if passed else 'fail'}")
    B1.RES[key] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2), "beats_random": round(beat, 1), "pass": bool(passed)}


def seasonal(t, kind):
    d = B1.etf(t)
    c, idx = d.AClose.to_numpy(), d.index
    out = []
    for y in range(idx[0].year, idx[-1].year + 1):
        if kind == "santa":
            fr = pd.date_range(pd.Timestamp(y, 12, 15), pd.Timestamp(y, 12, 21), freq="W-FRI")[0]
            i = idx.searchsorted(fr)
            j0 = idx.searchsorted(pd.Timestamp(y + 1, 1, 1))
            j = j0 + 2
        elif kind == "russell":
            i = idx.searchsorted(pd.Timestamp(y, 6, 24))
            j = idx.searchsorted(pd.Timestamp(y, 7, 1))
        elif kind == "easter":
            gf = easter(y) - pd.Timedelta(days=2)
            j = idx.searchsorted(gf) - 1                    # Thursday before Good Friday
            i = j - 1
        else:                                               # thanksgiving: 4th Thursday of November
            th = pd.date_range(pd.Timestamp(y, 11, 1), pd.Timestamp(y, 11, 30), freq="W-THU")[3]
            j = idx.searchsorted(th) - 1                    # Wednesday
            i = j - 1
        if 0 <= i < j < len(idx):
            out.append((i, j))
    return out, c


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month = (h + l_ - 7 * m + 114) // 31
    day = ((h + l_ - 7 * m + 114) % 31) + 1
    return pd.Timestamp(y, month, day)


# ------------------------------------------------------------------ 2 synthetic SPXU Heikin Ashi
def spxu_ha(start="2010-01-01", fee=0.009):
    d = B1.etf("SPY")
    d = d[d.index >= "2009-06-01"]
    pc = d.AClose.shift(1)
    rc = (d.AClose / pc - 1).fillna(0.0)
    c = (1 - 3 * rc - fee / 252).cumprod().to_numpy() * 100
    pcs = np.r_[c[0], c[:-1]]
    o = pcs * (1 - 3 * (d.AOpen / pc - 1).fillna(0.0).to_numpy())
    h = pcs * (1 - 3 * (d.ALow / pc - 1).fillna(0.0).to_numpy())
    l_ = pcs * (1 - 3 * (d.AHigh / pc - 1).fillna(0.0).to_numpy())
    hc = (o + h + l_ + c) / 4
    ho = np.empty_like(c)
    ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    bull = hc > ho
    s9, s8 = pd.Series(c).rolling(9).mean().to_numpy(), pd.Series(c).rolling(8).mean().to_numpy()
    idx = d.index
    k0 = idx.searchsorted(pd.Timestamp(start))
    rets, i, n = [], max(k0, 10), len(c)
    while i < n - 1:
        if bull[i] and bull[i - 1] and not bull[i - 2] and hc[i] > s9[i]:
            ep, peak, nb = c[i], c[i], 2
            j = i + 1
            while j < n - 1:
                peak = max(peak, c[j])
                nb = nb + 1 if bull[j] else nb
                if (not bull[j]) or nb >= 7 or c[j] < s8[j] or c[j] >= ep * 1.22 or c[j] <= peak * 0.97:
                    break
                j += 1
            rets.append((idx[i], c[j] * 0.9995 / (ep * 1.0005) - 1))
            i = j + 1
            continue
        i += 1
    return rets


# ------------------------------------------------------------------ 3 BTC SMA cross (daily, XM costs/swaps)
def sma_cross(f=2, s=116, shorts=True):
    B = R23.load("BTCUSD", "d1")
    c = B["c"]
    up = L.sma(c, f) > L.sma(c, s)
    a = B["atr"]
    sig = []
    for i in range(s + 2, B["n"] - 1):
        if up[i] and not up[i - 1]:
            sig.append((i, 1, c[i] - 100 * a[i], [], {}))
        elif shorts and (not up[i]) and up[i - 1]:
            sig.append((i, -1, c[i] + 100 * a[i], [], {}))
    rows = L.run_market(B, sig, lambda d: (~up) if d > 0 else up)
    # equity: % return per trade, compounded, 1x notional
    t = pd.DatetimeIndex(B["t"])
    rets = []
    for r in rows:
        fi = int(np.searchsorted(t, r["ny"]))
        risk = B["sp"][fi] / r["cost"]
        fp = B["o"][fi] + (B["sp"][fi] if r["dir"] > 0 else 0)
        rets.append(r["R"] * risk / fp)
    eq = np.prod([1 + x for x in rets])
    yrs = (t[-1] - t[s]).days / 365.25
    bh = c[-1] / c[s]
    return len(rows), eq ** (1 / yrs) - 1, bh ** (1 / yrs) - 1, np.array(rets)


# ------------------------------------------------------------------ 4 gold triple swap
def gold_triple(tf):
    d = pd.read_csv(ROOT / f"data/gold_{tf}.csv", parse_dates=["time"])
    d["sp"] = d.spread * 0.01
    swap = 16.81 * 3                                         # $ per lot (XM short swap, x3 on Wednesday)
    out = []
    for day, g in d.groupby(d.time.dt.normalize()):
        if day.dayofweek != 2:                               # Wednesday (server time)
            continue
        last = g.iloc[-1]
        nxt = d[d.time > last.time].head(1)
        if nxt.empty or (nxt.time.iloc[0] - last.time) > pd.Timedelta(hours=3):
            continue
        entry = last.close                                   # sell at bid
        exitp = nxt.open.iloc[0] + nxt.sp.iloc[0]            # buy back at ask
        price_pnl = (entry - exitp) * 100
        out.append({"day": day, "price": price_pnl, "total": price_pnl + swap, "spread": nxt.sp.iloc[0] * 100})
    return pd.DataFrame(out)


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 14 - results (plan: results/yt_hunt/batch14_PLAN.md)\n")
    say("== 1 Seasonal windows (Quantified Strategies)")
    for t, kinds in (("SPY", ("santa", "russell", "easter", "thanksgiving")), ("IWM", ("russell",)), ("QQQ", ("santa", "easter", "thanksgiving"))):
        for k in kinds:
            tr, c = seasonal(t, k)
            length = int(np.median([j - i for i, j in tr]))
            cal_line(f"AX8g8iy1CJE_{t}_{k}", f"{t} {k}", tr, c, length)

    say("\n== 2 Short the S&P via synthetic SPXU, Heikin Ashi rules (Kyle Spangler)")
    r = pd.Series([x for _, x in spxu_ha()])
    n_, mu, tt = tstat(r)
    say(f"   2010-2026: {n_} trades, win {100 * (r > 0).mean():.0f}%, avg {100 * mu:+.2f}% per trade, t {tt:+.1f}, compounded {100 * (np.prod(1 + r) - 1):+.0f}% total")
    B1.RES["w_KO5txpSD8"] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2)}

    say("\n== 3 BTC SMA cross, 1x, XM costs + swaps (Bitcoin Strategy; Bullmania 44/109)")
    for f, s, sh in ((2, 116, True), (2, 116, False), (2, 100, False), (2, 150, False), (5, 116, False), (10, 116, False), (44, 109, False)):
        n_, cg, bh, rets = sma_cross(f, s, sh)
        _, _, tt = tstat(rets)
        say(f"   SMA{f}/{s} {'long+short' if sh else 'long only':10s}: {n_} trades, {100 * cg:+.1f}%/yr (trade t {tt:+.1f}) | hold BTC {100 * bh:+.1f}%/yr")
        B1.RES[f"9AAghPcWFQ4_{f}_{s}_{int(sh)}"] = {"trades": n_, "cagr": round(100 * cg, 1), "bh_cagr": round(100 * bh, 1), "t": round(float(tt), 2)}

    say("\n== 4 Gold Wednesday triple-swap capture: short 16:55 NY -> cover at the 18:00 reopen (Prosperity Algo)")
    for tf in ("m5", "m1"):
        g = gold_triple(tf)
        if len(g):
            n_, mu, tt = tstat(g.total)
            say(f"   {tf.upper()}: {n_} Wednesdays, price move + spreads avg ${g.price.mean():+.1f}/lot (reopen spread ~${g.spread.median():.0f}), "
                f"+ swap $50.4 -> avg ${mu:+.1f}/lot, win {100 * (g.total > 0).mean():.0f}%, t {tt:+.1f}, worst ${g.total.min():+.0f}")
            B1.RES[f"UUuXG53SjlI_{tf}"] = {"n": int(n_), "avg_usd_lot": round(float(mu), 1), "t": round(float(tt), 2)}
    say("   (swap = today's XM short swap x3; the real swap changed over time with interest rates)")

    say("\n== 5 TLT month-end, 7-day version (Quantified Strategies, older video)")
    for lf, mode in ((7, "long"), (7, "both"), (4, "long")):
        rets, daily, bh = B12R.eom(long_from=lf, mode=mode)
        B12R.line(f"N7PnyY132fk_{lf}_{mode}", f"TLT {mode} from {lf}th-last day", rets, daily, bh)
    (OUT / "batch14_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch14_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
