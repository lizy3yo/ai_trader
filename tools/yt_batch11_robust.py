"""Hunt batch 11 robustness: Keltner EMA24 +- 2 ATR breakout with middle-line exit on BTC + ETH H4
(plan: results/yt_hunt/batch11_PLAN.md).

  python tools/yt_batch11_robust.py  -> results/yt_hunt/batch11_robust.txt + .json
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
import tools.yt_batch4_robust as B4R      # noqa: E402
import tools.yt_batch4_test as B4         # noqa: E402
import tools.yt_batch6_test as B6         # noqa: E402
import tools.yt_batch11_test as T         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
COINS = ("BTCUSD", "ETHUSD")


def rows_of(B, tf="H4", delay=0, **kw):
    sig, exf = T.keltner_mid(B, **kw)
    if delay:
        sig = [(i + delay, d, s, t, o) for i, d, s, t, o in sig]
    out = []
    for r in L.run_market(B, sig, exf):
        r.update(market=B["m"], tf=tf, R=r["R"] * B6.NOSTOP, coin=r["coin"] * B6.NOSTOP)
        out.append(r)
    return out


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 11 - robustness of the Keltner EMA24 +- 2 ATR breakout, middle-line exit, BTC + ETH H4\n")
    data = {m: R23.load(m, "h4") for m in COINS}
    base = sum((rows_of(B) for B in data.values()), [])
    B1.summarize("k_base", base, "base (length 24, x2)")
    for n, k in ((12, 2.0), (36, 2.0), (24, 1.0), (24, 3.0)):
        B1.summarize(f"k_{n}_{k}", sum((rows_of(B, n=n, k=k) for B in data.values()), []), f"length {n}, x{k:g}")
    rows = []
    for B in data.values():
        Bx = dict(B)
        Bx["sp"] = B["sp"] * 2
        rows += rows_of(Bx)
    B1.summarize("k_sp2", rows, "spread x2")
    B1.summarize("k_8h", sum((rows_of(B4R.resample_B(B, "8h"), tf="8h") for B in data.values()), []), "8-hour bars")
    B1.summarize("k_late", sum((rows_of(B, delay=1) for B in data.values()), []), "fill one bar late")
    df = pd.DataFrame(base)
    g = df.groupby(df.ny.dt.to_period("M")).R.sum()
    n_, mu, tt = tstat(g)
    top = df.R.sort_values(ascending=False)
    say(f"   grouped by month: {n_} months, avg {mu:+.3f}R, t {tt:+.1f}; top 10 trades = {100 * top.iloc[:10].sum() / df.R.sum():.0f}% of profit")
    # random long entries, same count, same exit
    rng = np.random.default_rng(11)
    pre = {}
    for m, B in data.items():
        sig, exf = T.keltner_mid(B)
        a = L.tv_atr(B, 24)
        ok = np.flatnonzero(np.isfinite(a) & (np.arange(B["n"]) >= 40) & (np.arange(B["n"]) < B["n"] - 1))
        k_used = sum(1 for r in base if r["market"] == m)
        pre[m] = (B, exf(1), ok, k_used, a)
    means = []
    for _ in range(200):
        rr = []
        for m, (B, ex, ok, k, a) in pre.items():
            pick = np.sort(rng.choice(ok, size=k, replace=False))
            sig = [(i, 1, B["c"][i] - B6.NOSTOP * 2 * a[i], [], {}) for i in pick]
            got = [r["R"] * B6.NOSTOP for r in L.run_market(B, sig, lambda d, e=ex: e)]
            rr += got
        means.append(np.mean(rr))
    means = np.array(means)
    say(f"   random long entries, same middle-line exit (200 draws): avg {means.mean():+.3f}R (95% range "
        f"{np.percentile(means, 2.5):+.3f} .. {np.percentile(means, 97.5):+.3f}) vs rule {df.R.mean():+.3f}R -> rule beats "
        f"{100 * (means < df.R.mean()).mean():.0f}% of draws")
    B1.RES["k_random"] = {"mean": round(float(means.mean()), 3), "p975": round(float(np.percentile(means, 97.5)), 3), "rule": round(float(df.R.mean()), 3)}
    # overlap with batch-4 BB + Force Index trades
    ov, tot = 0, 0
    for m, B in data.items():
        sig, ex = B4.bb_force(B)
        bbr = L.run_market(B, sig, lambda d: ex)
        t = pd.DatetimeIndex(B["t"])
        spans = [(r["ny"], t[min(np.searchsorted(t, r["ny"]) + r["bars"], B["n"] - 1)]) for r in bbr]
        for r in (x for x in base if x["market"] == m):
            tot += 1
            ov += any(a <= r["ny"] <= b for a, b in spans)
    say(f"   overlap with the batch-4 Bollinger + Force Index trades: {ov} of {tot} Keltner entries ({100 * ov / max(tot, 1):.0f}%) "
        f"happen while a BB+FI trade is open")
    B1.RES["k_overlap"] = {"overlap": ov, "total": tot}
    (OUT / "batch11_robust.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch11_robust.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
