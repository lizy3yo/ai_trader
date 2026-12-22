"""Round 114 extra: the as-built set at a fixed $ a trade, plain and with 0.05R / 0.10R worse fills on every trade."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round114 as T
import round110 as G
d = pd.read_pickle(Path(__file__).with_name("trades.pkl")); L = []
z = pd.Timestamp("2017-01-01"); d["a"], d["b"] = (d.tin - z) / pd.Timedelta(days=1), (d.tout - z) / pd.Timedelta(days=1); d = d.sort_values("a", kind="stable")
idx = pd.bdate_range("2017-01-01", "2026-11-04"); X = 57.75
for c in (0, .05, .10):
    x = T.daily(d.tout, d.R - c).reindex(idx, fill_value=0.0) * X
    L.append(f"each trade {c:.2f}R (${c * X:.1f}) worse:")
    for p, (a, b) in T.PER.items():
        y = x[a:b]; m = y.resample("ME").sum(); w = y.resample("W").sum()
        L.append(f"  {p}: ${y.mean():+.2f} a trading day, month avg ${m.mean():+.0f} middle ${m.median():+.0f} up {100 * (m > 0).mean():.0f}% best ${m.max():+,.0f} worst ${m.min():+,.0f} | week avg ${w.mean():+.0f} | days up {100 * (y > 0).mean():.0f}% down {100 * (y < 0).mean():.0f}% worst day ${y.min():+,.0f} | worst drop ${T.dd(y.to_numpy()):,.0f}")
    for acc in (1650, 3000, 5000):
        q = [T.odds(x[s:].to_numpy(), 1, acc) for s in ("2017-01-01", "2023-01-01", "2025-01-01")]
        L.append(f"  ${acc:,}: lose half in a year {' / '.join(f'{100 * v[1]:.0f}%' for v in q)}, lose 80% {' / '.join(f'{100 * v[2]:.0f}%' for v in q)} (years from 2017-26 / 2023-26 / 2025-26)")
e = [(t, X) for t in d.a[d.a > 2192]]; a, b = d.a.to_numpy(), d.b.to_numpy()
o = [int(((a <= t) & (b > t)).sum()) for t in a if t > 2192]; L.append(f"open at once 2023-26: usually {np.median(o):.0f}, most {max(o)} trades (${max(o) * X:.0f} at risk)")
t = "\n".join(L); print(t); Path(__file__).with_name("stress.txt").write_text(t, encoding="utf-8")
