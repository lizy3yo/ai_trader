"""YouTube hunt batch 30 (2026-11-27). Plan: results/yt_hunt/batch30_PLAN.md (written before testing).

  python tools/yt_batch30_test.py   -> results/yt_hunt/batch30_results.txt + batch30_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


# ------------------------------------------------------------------ A: presidential cycle
def in_window(idx):
    y, m = idx.year, idx.month
    return ((y % 4 == 2) & (m >= 10)) | (y % 4 == 3)


def cycle(px, rf_daily, label, key, counts=True):
    r = px.pct_change().dropna()
    rf = rf_daily.reindex(r.index).fillna(0.0)
    inw = in_window(r.index)
    sw = np.r_[False, inw[1:] != inw[:-1]]
    strat = np.where(inw, r, rf) - 0.0005 * sw
    eq = pd.Series(np.cumprod(1 + strat), index=r.index)
    hold = pd.Series(np.cumprod(1 + r), index=r.index)

    def stats(e, d):
        yrs = (e.index[-1] - e.index[0]).days / 365.25
        cagr = e.iloc[-1] ** (1 / yrs) - 1
        dd = (e / e.cummax() - 1).min()
        ex = d - rf.to_numpy()
        sh = ex.mean() / ex.std() * np.sqrt(252)
        return cagr, dd, sh
    c1, d1, s1 = stats(eq, strat)
    c2, d2, s2 = stats(hold, r.to_numpy())
    mo = (1 + r).resample("ME").prod() - 1
    mw = in_window(mo.index)
    t = welch(mo[mw], mo[~mw])
    mid = len(mo) // 2
    g1 = mo.iloc[:mid][mw[:mid]].mean() - mo.iloc[:mid][~mw[:mid]].mean()
    g2 = mo.iloc[mid:][mw[mid:]].mean() - mo.iloc[mid:][~mw[mid:]].mean()
    # rank among the 48 possible 15-month windows of the 4-year cycle
    ph = (mo.index.year % 4) * 12 + (mo.index.month - 1)          # 0..47
    vals = []
    for s0 in range(48):
        w = ((ph - s0) % 48) < 15
        vals.append(mo[w].mean())
    rank = 1 + int(np.sum(np.array(vals) > vals[(2 * 12 + 9)]))
    ok = t >= 3 and g1 > 0 and g2 > 0 and s1 >= s2
    verdict = ('PASS' if ok else 'fail') if counts else f"{'would pass' if ok else 'would fail'} (extra cut, not in the plan - does not count)"
    ok = ok and counts
    say(f"   {label}: in-window months {100 * mo[mw].mean():+.2f}% vs other months {100 * mo[~mw].mean():+.2f}%, Welch t {t:+.1f}, "
        f"gap halves {100 * g1:+.2f}/{100 * g2:+.2f}% | strategy {100 * c1:.1f}%/yr, worst {100 * d1:.0f}%, Sharpe {s1:.2f} vs hold "
        f"{100 * c2:.1f}%/yr, worst {100 * d2:.0f}%, Sharpe {s2:.2f} | window ranks {rank}/48 -> {verdict}")
    B1.RES[key] = {"t": round(float(t), 2), "in_pct": round(100 * mo[mw].mean(), 3), "out_pct": round(100 * mo[~mw].mean(), 3),
                   "cagr": round(100 * c1, 2), "hold_cagr": round(100 * c2, 2), "sharpe": round(float(s1), 2),
                   "hold_sharpe": round(float(s2), 2), "rank48": rank, "pass": bool(ok)}


def part_a():
    say("A. Presidential Election Cycle (2JrqplU9wLc): S&P from October of the midterm year to the end of the pre-election year")
    irx = pd.read_csv(ROOT / "data/etf/irx_d1.csv", parse_dates=["Date"]).set_index("Date").Close
    rf = (irx / 100 / 252).clip(lower=0)
    g = pd.read_csv(ROOT / "data/etf/gspc_d1.csv", parse_dates=["Date"]).set_index("Date").Close
    cycle(g, rf, "S&P 500 index 1928-2026 (price only; cash 0 before 1960)", "2JrqplU9wLc_GSPC")
    cycle(g[g.index >= "1960-01-01"], rf, "S&P 500 index 1960-2026", "2JrqplU9wLc_GSPC60", counts=False)
    spy = B1.etf("SPY").AClose
    cycle(spy, rf, "SPY total return 1993-2026", "2JrqplU9wLc_SPY")


# ------------------------------------------------------------------ B: Gotobi
def gotobi_dates(days):
    """days: sorted business days (Tokyo dates with data). Returns the set of Gotobi settlement dates."""
    days = pd.DatetimeIndex(sorted(set(days)))
    out = set()
    for y in range(days[0].year, days[-1].year + 1):
        for m in range(1, 13):
            last = (pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)).day
            for dd in (5, 10, 15, 20, 25, 30):
                if dd > last:
                    continue
                d = pd.Timestamp(y, m, dd)
                while d.dayofweek >= 5:
                    d -= pd.Timedelta(days=1)
                out.add(d)
    return out


def part_b():
    say("B. Gotobi days, USDJPY: buy at 03:00 Tokyo, sell at 10:00 Tokyo (~9:55 fix)")
    B = R23.load("USDJPY", "h1")
    t = pd.DatetimeIndex(B["t"]).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("Asia/Tokyo")
    o, sp = B["o"], B["sp"]
    df = pd.DataFrame({"t": t, "o": o, "sp": sp}).dropna(subset=["t"])
    df["day"] = df.t.dt.tz_localize(None).dt.normalize()
    df["h"] = df.t.dt.hour
    got = gotobi_dates(df.day[df.t.dt.dayofweek < 5])

    def window(h0, h1, d):
        a = df[df.h == h0].groupby("day").first()
        b = df[df.h == h1].groupby("day").first()
        j = a.join(b, lsuffix="0", rsuffix="1", how="inner")
        j = j[j.index.dayofweek < 5]
        if d > 0:
            ret = (j.o1 - (j.o0 + j.sp0)) / j.o0 * 1e4      # bp; buy at ask, sell at bid
        else:
            ret = ((j.o0) - (j.o1 + j.sp1)) / j.o0 * 1e4
        return ret, j.index.isin(list(got))
    r, g = window(3, 10, 1)
    rg, ro = r[g], r[~g]
    n, mu, tt = tstat(rg)
    tw = welch(rg, ro)
    half = rg.index < "2018-07-01"
    h1, h2 = rg[half].mean(), rg[~half].mean()
    ok = tt >= 3 and tw >= 2 and h1 > 0 and h2 > 0
    pip = 100 / 1e4 * 150  # bp -> approx pips at 150 is noted in text only
    say(f"   Gotobi mornings: {n} trades, win {100 * (rg > 0).mean():.0f}%, avg {mu:+.2f} bp after spread, t {tt:+.1f} | ordinary mornings "
        f"{len(ro)} avg {ro.mean():+.2f} bp | gap Welch t {tw:+.1f} | halves {h1:+.2f}/{h2:+.2f} bp -> {'PASS' if ok else 'fail'}")
    for y0, y1 in (("2010", "2017"), ("2018", "2021"), ("2022", "2026")):
        s = rg[(rg.index >= y0) & (rg.index <= y1 + "-12-31")]
        so = ro[(ro.index >= y0) & (ro.index <= y1 + "-12-31")]
        say(f"     {y0}-{y1}: Gotobi {len(s)} avg {s.mean():+.2f} bp win {100 * (s > 0).mean():.0f}% | ordinary avg {so.mean():+.2f} bp")
    B1.RES["TxNrfJ_E_mY_morning"] = {"trades": int(n), "avg_bp": round(float(mu), 2), "t": round(float(tt), 2),
                                     "ordinary_bp": round(float(ro.mean()), 2), "gap_t": round(float(tw), 2), "pass": bool(ok)}
    r2, g2 = window(10, 12, -1)
    n2, mu2, t2 = tstat(r2[g2])
    say(f"   Post-fix fade (sell 10:00, buy back 12:00 Tokyo) on Gotobi days: {n2} trades, avg {mu2:+.2f} bp, t {t2:+.1f} (report only)")
    B1.RES["TxNrfJ_E_mY_fade"] = {"trades": int(n2), "avg_bp": round(float(mu2), 2), "t": round(float(t2), 2)}


def main():
    B1.RES.clear()
    B1.LINES.clear()
    part_a()
    part_b()
    v = any(x.get("pass") for x in B1.RES.values())
    say(f"Verdict: {'a rule passes - robustness checks next' if v else 'no pass in batch 30'}")
    (OUT / "batch30_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch30_results.json").write_text(json.dumps(B1.RES, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
