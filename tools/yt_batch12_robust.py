"""Hunt batch 12 robustness: TLT end-of-month long / start-of-month short (plan: results/yt_hunt/batch12_PLAN.md).

  python tools/yt_batch12_robust.py  -> results/yt_hunt/batch12_robust.txt + .json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch12_test as T         # noqa: E402

OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat


def eom(ticker="TLT", long_from=4, short_to=7, mode="both", cost=0.0003):
    d = B1.etf(ticker)
    c, idx = d.AClose.to_numpy(), d.index
    dom, dfe = T.month_pos(idx)
    r = pd.Series(c).pct_change().fillna(0.0).to_numpy()
    w, rets = np.zeros(len(c)), []
    for i in range(len(c) - 1):
        if mode in ("long", "both") and dfe[i] == long_from:
            j = min(i + long_from - 1, len(c) - 1)
            w[i + 1:j + 1] = 1.0
            rets.append((idx[i], c[j] * (1 - cost) / (c[i] * (1 + cost)) - 1))
        if mode in ("short", "both") and dfe[i] == 1:
            j = i + 1
            while j < len(c) - 1 and dom[j] != short_to:
                j += 1
            w[i + 1:j + 1] = -1.0
            rets.append((idx[i], -(c[j] / c[i] - 1) - 2 * cost))
    daily = pd.Series(w * r, index=idx) - pd.Series(np.r_[0, np.abs(np.diff(w))] * cost, index=idx)
    return pd.Series([x for _, x in rets], index=pd.DatetimeIndex([t for t, _ in rets])), daily, pd.Series(r, index=idx)


def line(key, label, rets, daily, bh):
    n_, mu, tt = tstat(rets)
    a, s = B1.stats_equity((1 + bh).cumprod()), B1.stats_equity((1 + daily).cumprod())
    say(f"   {label:38s} {n_} trades, avg {100 * mu:+.3f}%, t {tt:+.1f} | {s[0]:.1f}%/yr, worst drop {s[1]:.0f}%, Sharpe {s[2]:.2f} (hold {a[0]:.1f}%, {a[1]:.0f}%)")
    B1.RES[key] = {"trades": int(n_), "avg_pct": round(100 * float(mu), 3), "t": round(float(tt), 2), "cagr": round(s[0], 2), "dd": round(s[1], 1), "sharpe": round(s[2], 2)}


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 12 - robustness of the TLT end-of-month rule (long last 4 days, short to day 7)\n")
    line("base", "TLT long+short (base)", *eom())
    line("long", "TLT long only", *eom(mode="long"))
    for lf in (3, 5):
        line(f"lf{lf}", f"TLT long from {lf}th-last day", *eom(long_from=lf, mode="long"))
    for st in (5, 9):
        line(f"st{st}", f"TLT short covered day {st}", *eom(short_to=st, mode="short"))
    line("cost3", "TLT long+short, costs x3", *eom(cost=0.0009))
    for t in ("IEF", "SHY"):
        line(f"{t}", f"{t} long+short", *eom(ticker=t))
        line(f"{t}_long", f"{t} long only", *eom(ticker=t, mode="long"))
    rets, daily, bh = eom()
    y = (1 + daily).resample("YE").prod() - 1
    say(f"\n   years positive: {(y > 0).sum()} of {len(y)}; worst year {100 * y.min():+.1f}% ({y.idxmin().year})")
    say("   by year: " + ", ".join(f"{d.year} {100 * v:+.0f}%" for d, v in y.items()))
    r16, d16, b16 = rets[rets.index >= "2016-01-01"], daily[daily.index >= "2016-01-01"], bh[bh.index >= "2016-01-01"]
    line("y2016", "TLT long+short 2016+ only", r16, d16, b16)
    # random 4-day long windows
    lr, _, _ = eom(mode="long")
    d = B1.etf("TLT")
    c = d.AClose.to_numpy()
    rng = np.random.default_rng(12)
    ok = np.arange(0, len(c) - 4)
    means = np.array([np.mean(c[(p := rng.choice(ok, len(lr), replace=False)) + 3] / c[p] - 1 - 0.0006) for _ in range(1000)])
    say(f"   random 4-day long TLT windows (1,000 draws): avg {100 * means.mean():+.3f}% (97.5th pct {100 * np.percentile(means, 97.5):+.3f}%) "
        f"vs rule {100 * lr.mean():+.3f}% -> rule beats {100 * (means < lr.mean()).mean():.1f}% of draws")
    (OUT / "batch12_robust.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch12_robust.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
