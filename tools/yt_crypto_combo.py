"""Two crypto breakout passes combined (plan: results/yt_hunt/crypto_combo_PLAN.md).

  python tools/yt_crypto_combo.py   -> results/yt_hunt/crypto_combo.txt + .json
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
import tools.yt_batch4_test as B4         # noqa: E402
import tools.yt_batch6_test as B6         # noqa: E402
import tools.yt_batch11_test as B11       # noqa: E402

OUT = ROOT / "results/yt_hunt"
say = B1.say
COINS = ("BTCUSD", "ETHUSD")


def trades(B, rule):
    """List of (fi, ex, path) where path[k] = cumulative R at bar fi+k (last = final R incl. costs/swaps)."""
    if rule == "A":
        sig, ex = B4.bb_force(B)
        rows = L.run_market(B, sig, lambda d: ex)
        scale = 1.0
    else:
        sig, exf = B11.keltner_mid(B)
        rows = L.run_market(B, sig, exf)
        scale = B6.NOSTOP
    t = pd.DatetimeIndex(B["t"])
    c, sp = B["c"], B["sp"]
    out = []
    for r in rows:
        fi = int(np.searchsorted(t, r["ny"]))
        ex = fi + int(r["bars"])
        risk = sp[fi] / r["cost"] / scale                     # risk unit (A: 2 ATR stop, B: 2 ATR)
        fp = B["o"][fi] + sp[fi]
        path = (c[fi:ex + 1] - fp) / risk
        path[-1] = r["R"] * scale
        out.append({"fi": fi, "ex": ex, "path": path, "R": r["R"] * scale, "ny": r["ny"], "rule": rule})
    return out


def one_per_coin(tr):
    tr = sorted(tr, key=lambda x: x["fi"])
    keep, busy = [], -1
    for x in tr:
        if x["fi"] > busy:
            keep.append(x)
            busy = x["ex"]
    return keep


def equity(sets, data, risk):
    """sets: {coin: [trades]} -> equity series on the union of 4h times (marked to market)."""
    parts = []
    for m, tr in sets.items():
        t = pd.DatetimeIndex(data[m]["t"])
        dR = np.zeros(len(t))
        for x in tr:
            p = x["path"]
            dR[x["fi"]:x["ex"] + 1] += np.diff(np.r_[0.0, p])
        parts.append(pd.Series(dR, index=t))
    allr = pd.concat(parts, axis=1).fillna(0.0).sum(axis=1).sort_index()
    allr = allr.groupby(level=0).sum()
    return (1 + risk * allr).cumprod()


def stats(eq):
    d = eq.resample("D").last().dropna()
    cagr, dd, sh = B1.stats_equity(d)
    m = d.resample("ME").last().pct_change().dropna()
    y = d.resample("YE").last().pct_change().dropna()
    return cagr, dd, sh, 100 * (m > 0).mean(), 100 * y.min(), y


def line(label, eq):
    cagr, dd, sh, mp, wy, y = stats(eq)
    say(f"   {label:38s} CAGR {cagr:6.1f}%  worst drop {dd:5.0f}%  Sharpe {sh:4.2f}  months up {mp:3.0f}%  worst year {wy:+.0f}%")
    B1.RES[label] = {"cagr": round(cagr, 1), "dd": round(dd, 1), "sharpe": round(sh, 2), "months_up": round(mp), "worst_year": round(wy, 1)}
    return y


def main():
    B1.LINES.clear()
    B1.RES.clear()
    data = {m: R23.load(m, "h4") for m in COINS}
    A = {m: trades(B, "A") for m, B in data.items()}
    Bk = {m: trades(B, "B") for m, B in data.items()}
    both = {m: A[m] + Bk[m] for m in COINS}
    one = {m: one_per_coin(A[m] + Bk[m]) for m in COINS}
    start = max(pd.Timestamp(data[m]["t"][0]) for m in COINS)
    say("CRYPTO BREAKOUT COMBO - BTC + ETH 4h, XM costs + swaps, marked to market (plan: crypto_combo_PLAN.md)")
    say(f"   trades: A {sum(len(v) for v in A.values())}, B {sum(len(v) for v in Bk.values())}, "
        f"one-per-coin {sum(len(v) for v in one.values())}; common start {start.date()}\n")
    ys = {}
    for risk in (0.01, 0.005):
        say(f"== {100 * risk:g}% risk per trade")
        for lab, s in (("A Bollinger + Force Index", A), ("B Keltner middle exit", Bk), ("A + B both", both), ("A + B, one position per coin", one)):
            eq = equity(s, data, risk)
            eq = eq[eq.index >= start]
            ys[(risk, lab)] = line(f"{lab} @ {100 * risk:g}%", eq / eq.iloc[0])
        say("")
    # buy and hold 50/50, yearly rebalance (spot-style, no CFD swaps)
    px = pd.concat({m: pd.Series(data[m]["c"], index=pd.DatetimeIndex(data[m]["t"])) for m in COINS}, axis=1).ffill().dropna()
    px = px[px.index >= start].resample("D").last().dropna()
    r = px.pct_change().fillna(0.0)
    w, vals = np.array([0.5, 0.5]), []
    for k, (dte, rr) in enumerate(r.iterrows()):
        w = w * (1 + rr.to_numpy())
        if k and dte.year != r.index[k - 1].year:
            w = np.full(2, w.sum() / 2)
        vals.append(w.sum())
    line("buy-and-hold 50/50 BTC+ETH (no swaps)", pd.Series(vals, index=px.index))
    # correlation of monthly R
    def monthly(s):
        rows = [(x["ny"], x["R"]) for v in s.values() for x in v]
        return pd.Series([r for _, r in rows], index=pd.DatetimeIndex([n for n, _ in rows])).resample("ME").sum()
    ma, mb = monthly(A), monthly(Bk)
    j = pd.concat([ma, mb], axis=1).fillna(0.0)
    say(f"\n   correlation of monthly results A vs B: {j.corr().iloc[0, 1]:+.2f}")
    say("   by year @1% (A / B / A+B one-per-coin): " + ", ".join(
        f"{d.year} {100 * ys[(0.01, 'A Bollinger + Force Index')].get(d, np.nan):+.0f}/"
        f"{100 * ys[(0.01, 'B Keltner middle exit')].get(d, np.nan):+.0f}/"
        f"{100 * ys[(0.01, 'A + B, one position per coin')].get(d, np.nan):+.0f}"
        for d in ys[(0.01, 'A + B, one position per coin')].index))
    (OUT / "crypto_combo.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "crypto_combo.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
