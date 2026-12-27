"""Part 2 extras from the saved trades of `round124.py entry`: the three setups together, original exits."""
from pathlib import Path
import numpy as np, pandas as pd
ST = ("ATR3", "ATR2", "WICK1", "WICK1-0.5", "WICK1-1", "BODY1", "BODY1-0.5", "BODY1-1"); MO = np.array([72, 24, 23]); H = Path(__file__).resolve().parent
T = pd.read_pickle(H / "trades.pkl"); T = T[(T.f == 0) & (T.x == 5) & (((T.sym == "GOLD") & (T.s == 2)) | ((T.sym != "GOLD") & (T.s == 9)))]
f = lambda v: " / ".join(f"{x:+.0f}" for x in v)  # noqa: E731
out = []
for u, n in enumerate(ST):
    g = T[T.u == u].sort_values("tout"); v = g.R * 33
    pm = lambda c, k=0: np.array([(q := g[c][g.per == p] * 33).sum() - q.nlargest(k).sum() for p in range(3)]) / MO  # noqa: E731,B023
    dd = [(np.maximum.accumulate(np.r_[0, c])[1:] - c).max() for p in range(3) for c in [(v[g.per == p]).cumsum().to_numpy()]]
    out.append(f"{n:9} avg ${pm('R') @ MO / 119:.0f} | $ a month {f(pm('R'))} | 1.5x spread {f(pm('R15'))} | without best 2 {f(pm('R', 2))} | best 5 {f(pm('R', 5))} | per $100 of each period's drop {' / '.join(f'{100 * a / b:.0f}' for a, b in zip(pm('R'), dd))} | {len(g) / 119:.1f} trades a month, average win ${v[v > 0].mean():.0f}, loss ${v[v <= 0].mean():.0f}, worst loss ${v.min():.0f}")
print("\n".join(out)); (H / "entry_extra.txt").write_text("\n".join(out), encoding="utf-8")
