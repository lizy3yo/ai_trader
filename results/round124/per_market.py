"""The by-hand set per market: original exits, each stop. Needs trades.pkl of `python tools/round124.py entry`."""
from pathlib import Path
import numpy as np, pandas as pd
ST = ("ATR3", "ATR2", "WICK1", "WICK1-0.5", "WICK1-1", "BODY1", "BODY1-0.5", "BODY1-1"); MO = np.array([72, 24, 23]); H = Path(__file__).resolve().parent
T = pd.read_pickle(H / "trades.pkl"); T = T[(T.f == 0) & (T.x == 5) & (((T.sym == "GOLD") & (T.s == 2)) | ((T.sym != "GOLD") & (T.s == 9)))]
out = []
for s in ("GOLD", "BTCUSD", "ETHUSD", "ALL"):
    out.append(s)
    for u, n in enumerate(ST):
        g = T[(T.u == u) & ((T.sym == s) | (s == "ALL"))].sort_values("tout"); v = g.R * 33; c = v.cumsum().to_numpy()
        l = (g.R <= 0).astype(int).reset_index(drop=True); per = [v[g.per == p].sum() / m for p, m in enumerate(MO)]
        b5 = [(v[g.per == p].sum() - v[g.per == p].nlargest(5).sum()) / m for p, m in enumerate(MO)]
        out.append(f"  {n:9} avg ${v.sum() / 119:6.1f} | {' / '.join(f'{x:+.0f}' for x in per)} | win {100 * (g.R > 0).mean():.0f}% | {int(l.groupby((l == 0).cumsum()).sum().max())} in a row | drop ${(np.maximum.accumulate(np.r_[0, c])[1:] - c).max():,.0f} | {len(g) / 119:.1f} trades a month | per $100 of drop {100 * v.sum() / 119 / (np.maximum.accumulate(np.r_[0, c])[1:] - c).max():.1f} | without best 5 a period {' / '.join(f'{x:+.0f}' for x in b5)}")
print("\n".join(out)); (H / "per_market.txt").write_text("\n".join(out), encoding="utf-8")
