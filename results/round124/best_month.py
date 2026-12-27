"""Best and worst calendar months (by closing date, $33 a trade) of the by-hand set, per stop and per market, original exits. Needs trades.pkl of `python tools/round124.py entry`."""
from pathlib import Path
import numpy as np, pandas as pd
ST = ("ATR3", "ATR2", "WICK1", "WICK1-0.5", "WICK1-1", "BODY1", "BODY1-0.5", "BODY1-1"); H = Path(__file__).resolve().parent
T = pd.read_pickle(H / "trades.pkl"); T = T[(T.f == 0) & (T.x == 5)]
ALL = pd.period_range("2017-01", "2026-11", freq="M")


def line(n, g):
    m = (g.R * 33).groupby(pd.DatetimeIndex(g.tout).to_period("M")).sum().reindex(ALL, fill_value=0); t = m.nlargest(3); y = m[m.index >= "2025-01"]
    return (f"{n:34} best " + ", ".join(f"{k} ${v:+,.0f}" for k, v in t.items()) + f" | worst {m.idxmin()} ${m.min():+,.0f} | middle ${m.median():+.0f} | months up {100 * (m > 0).mean():.0f}%, over $400 {int((m >= 400).sum())} of {len(m)}"
            f" | best since 2025 {y.idxmax()} ${y.max():+,.0f} | best 3 months are {100 * t.sum() / m.sum():.0f}% of all profit")


base = {"GOLD": 2, "BTCUSD": 9, "ETHUSD": 9}
get = lambda s, u, k=None: T[(T.sym == s) & (T.s == (base[s] if k is None else k)) & (T.u == u)]  # noqa: E731
out = []
for u in range(8):
    out.append(line(f"ALL THREE {ST[u]}", pd.concat([get(s, u) for s in base])))
out.append(line("gold wick, BTC 2 ATR, ETH wick", pd.concat([get("GOLD", 2), get("BTCUSD", 1), get("ETHUSD", 2)])))
for s in base:
    out += [line(f"{s} {ST[u]}", get(s, u)) for u in (1, 2, 5)]
for k, t in ((10, "5m"), (11, "15m")):
    out.append(line(f"gold 2 ATR + crypto {t} trigger 3 ATR", pd.concat([get("GOLD", 1), get("BTCUSD", 0, k), get("ETHUSD", 0, k)])))
print("\n".join(out)); (H / "best_month.txt").write_text("\n".join(out), encoding="utf-8")
