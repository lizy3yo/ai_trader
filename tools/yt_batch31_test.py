"""YouTube hunt batch 31 (2026-11-27). Plan: results/yt_hunt/batch31_PLAN.md (written before testing).

  python tools/yt_batch31_test.py   -> results/yt_hunt/batch31_results.txt + batch31_results.json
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
from tools.yt_batch30_test import welch   # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def timing(px, rf_daily, inv_mask_fn, label):
    """Daily strategy: invested when inv_mask_fn(dates) is True else T-bills. Returns (cagr, dd, sharpe) for strat and hold."""
    r = px.pct_change().dropna()
    rf = rf_daily.reindex(r.index).fillna(0.0)
    inv = inv_mask_fn(r.index)
    sw = np.r_[False, inv[1:] != inv[:-1]]
    strat = np.where(inv, r, rf) - 0.0005 * sw

    def st(d):
        e = np.cumprod(1 + d)
        yrs = (r.index[-1] - r.index[0]).days / 365.25
        ex = d - rf.to_numpy()
        return e[-1] ** (1 / yrs) - 1, (e / np.maximum.accumulate(e) - 1).min(), ex.mean() / ex.std() * np.sqrt(252)
    return st(strat), st(r.to_numpy())


def yearly_parts(px):
    y = px.resample("YE").last()
    jan = px.resample("ME").last()
    out = []
    for yr in range(px.index[0].year + 1, px.index[-1].year + 1):
        try:
            p_dec = y[y.index.year == yr - 1].iloc[0]
            p_jan = jan[(jan.index.year == yr) & (jan.index.month == 1)].iloc[0]
            p_jun = jan[(jan.index.year == yr) & (jan.index.month == 6)].iloc[0]
            p_end = y[y.index.year == yr].iloc[0]
        except IndexError:
            continue
        if yr == px.index[-1].year and px.index[-1].month < 12:
            p_end = px.iloc[-1]
        out.append({"y": yr, "jan": p_jan / p_dec - 1, "rest": p_end / p_jan - 1, "h1": p_jun / p_dec - 1, "h2": p_end / p_jun - 1})
    return pd.DataFrame(out).set_index("y")


def part_a(series, rf):
    say("A. January barometer (Y8pFmOMluTs): down January -> T-bills February-December")
    for lab, px, key in series:
        Y = yearly_parts(px)
        up, dn = Y.rest[Y.jan >= 0], Y.rest[Y.jan < 0]
        t = welch(up, dn)
        mid = (Y.index.min() + Y.index.max()) / 2
        g1 = Y.rest[(Y.index <= mid) & (Y.jan >= 0)].mean() - Y.rest[(Y.index <= mid) & (Y.jan < 0)].mean()
        g2 = Y.rest[(Y.index > mid) & (Y.jan >= 0)].mean() - Y.rest[(Y.index > mid) & (Y.jan < 0)].mean()
        down_years = set(Y.index[Y.jan < 0])

        def mask(idx):
            return ~((idx.month >= 2) & idx.year.isin(list(down_years)))
        (c1, d1, s1), (c2, d2, s2) = timing(px, rf, mask, lab)
        ok = t >= 3 and g1 > 0 and g2 > 0 and s1 >= s2
        say(f"   {lab}: Feb-Dec after up January {100 * up.mean():+.1f}% (n {len(up)}) vs after down January {100 * dn.mean():+.1f}% (n {len(dn)}), "
            f"Welch t {t:+.1f}, gap halves {100 * g1:+.1f}/{100 * g2:+.1f}% | strategy {100 * c1:.1f}%/yr worst {100 * d1:.0f}% Sharpe {s1:.2f} vs hold "
            f"{100 * c2:.1f}%/yr worst {100 * d2:.0f}% Sharpe {s2:.2f} -> {'PASS' if ok else 'fail'}")
        B1.RES[f"Y8pFmOMluTs_{key}"] = {"t": round(float(t), 2), "up_pct": round(100 * up.mean(), 2), "down_pct": round(100 * dn.mean(), 2),
                                        "cagr": round(100 * c1, 2), "hold_cagr": round(100 * c2, 2), "sharpe": round(float(s1), 2),
                                        "hold_sharpe": round(float(s2), 2), "pass": bool(ok)}


def part_b(series, rf):
    say("B. First-half filter (_rXJFL5S20Y): hold July-December only after a positive January-June")
    for lab, px, key in series:
        Y = yearly_parts(px)
        Y = Y[Y.index < px.index[-1].year] if px.index[-1].month < 12 else Y
        pos, neg = Y.h2[Y.h1 > 0], Y.h2[Y.h1 <= 0]
        t = welch(pos, neg)
        tr = pos - 0.001
        t_vs_all = welch(tr, Y.h2)
        mid = (Y.index.min() + Y.index.max()) / 2
        g1 = Y.h2[(Y.index <= mid) & (Y.h1 > 0)].mean() - Y.h2[(Y.index <= mid) & (Y.h1 <= 0)].mean()
        g2 = Y.h2[(Y.index > mid) & (Y.h1 > 0)].mean() - Y.h2[(Y.index > mid) & (Y.h1 <= 0)].mean()
        ok = t >= 3 and g1 > 0 and g2 > 0 and t_vs_all >= 2
        say(f"   {lab}: Jul-Dec after positive H1 {100 * pos.mean():+.1f}% (n {len(pos)}) vs after negative H1 {100 * neg.mean():+.1f}% (n {len(neg)}), "
            f"Welch t {t:+.1f}, gap halves {100 * g1:+.1f}/{100 * g2:+.1f}% | rule's trade vs holding every Jul-Dec ({100 * Y.h2.mean():+.1f}%) t {t_vs_all:+.1f}"
            f" -> {'PASS' if ok else 'fail'}")
        B1.RES[f"_rXJFL5S20Y_{key}"] = {"t": round(float(t), 2), "pos_pct": round(100 * pos.mean(), 2), "neg_pct": round(100 * neg.mean(), 2),
                                        "trades": int(len(pos)), "t_vs_all": round(float(t_vs_all), 2), "pass": bool(ok)}


def lhh_rows(B, tf):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    t = pd.DatetimeIndex(B["t"])
    day = t.normalize()
    df = pd.DataFrame({"h": h, "l": l, "day": day})
    rng = df.groupby("day").agg(hi=("h", "max"), lo=("l", "min"))
    adr = (rng.hi - rng.lo).rolling(14).mean().shift(1)            # previous 14 days only
    step = 15 if tf == "m15" else 5
    mins = t.hour * 60 + t.minute
    close_bar = 16 * 60 - step                                       # bar ending 16:00
    sig_bar = 15 * 60 + 30 - step                                    # bar ending 15:30
    exit_bar = (16 * 60 - step) if tf == "m15" else (15 * 60 + 50)   # ends 16:00 (M15) / 15:55 (M5)
    prev_close = {}
    idx_close = np.flatnonzero(mins == close_bar)
    for i in idx_close:
        prev_close[day[i]] = c[i]
    days = sorted(prev_close)
    prior = {days[j]: prev_close[days[j - 1]] for j in range(1, len(days))}
    rows = []
    for i in np.flatnonzero(mins == sig_bar):
        dd = day[i]
        if dd not in prior or dd not in adr.index or not np.isfinite(adr.loc[dd]) or i + 1 >= n:
            continue
        a = adr.loc[dd]
        mv = c[i] - prior[dd]
        if abs(mv) < 0.25 * a:
            continue
        k = i + 1
        ex = np.flatnonzero((mins[k:k + 12] == exit_bar) & (day[k:k + 12] == dd))
        if not len(ex):
            continue
        end = k + ex[0]
        d = 1 if mv > 0 else -1
        fp = o[k] + (sp[k] if d > 0 else 0.0)
        stop = fp - d * 0.25 * a
        R, exi = L.walk_custom(B, k, d, fp, stop, None, (), False, end)
        if np.isfinite(R):
            rows.append({"ny": t[k], "dir": d, "R": R, "market": B["m"], "tf": tf.upper(), "coin": L.coin_matched(B, k, exi, 0.25 * a)})
    return rows


def part_c():
    say("C. Last-half-hour momentum (y9vzAlgmFvA): 15:30 move >= 0.25 ADR -> follow it to the close, stop 0.25 ADR")
    for tf in ("m15", "m5"):
        rows = []
        for m in ("US100Cash", "US500Cash"):
            rows += lhh_rows(R23.load(m, tf), tf)
        B1.summarize(f"y9vzAlgmFvA_{tf}", rows, f"US100 + US500 {tf.upper()}")
        B1.summarize(f"y9vzAlgmFvA_{tf}_nq", [r for r in rows if r["market"] == "US100Cash"], f"US100 only {tf.upper()} (video)")


def main():
    B1.RES.clear()
    B1.LINES.clear()
    irx = pd.read_csv(ROOT / "data/etf/irx_d1.csv", parse_dates=["Date"]).set_index("Date").Close
    rf = (irx / 100 / 252).clip(lower=0)
    g = pd.read_csv(ROOT / "data/etf/gspc_d1.csv", parse_dates=["Date"]).set_index("Date").Close
    dji = pd.read_csv(ROOT / "data/etf/dji_d1.csv", parse_dates=["Date"]).set_index("Date").Close
    spy = B1.etf("SPY").AClose
    part_a([("S&P 500 1928-2026", g, "GSPC"), ("SPY 1993-2026", spy, "SPY")], rf)
    part_b([("S&P 500 1928-2026", g, "GSPC"), ("Dow 1992-2026", dji, "DJI"), ("SPY 1993-2026", spy, "SPY")], rf)
    part_c()
    v = any(x.get("pass") for x in B1.RES.values())
    say(f"Verdict: {'a rule passes - robustness checks next' if v else 'no pass in batch 31'}")
    (OUT / "batch31_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch31_results.json").write_text(json.dumps(B1.RES, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
