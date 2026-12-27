"""The user's exact rule (20/50 zone, red body, engulfing + close above, 4h 200 EMA, candle low - 1 ATR) in dollars a month."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import numpy as np  # noqa: E402
import round123 as Z  # noqa: E402
X, D = Z.X, Z.D

if __name__ == "__main__":
    ex = {"GOLD": (1, 2, 3, 5), "CRYPTO": (1, 2, 4, 5)}
    cell = lambda ti, ri, x: int(np.ravel_multi_index((0, 0, ti, ri, 1, x), Z.DIM))  # noqa: E731
    cells = {g: [cell(3, 1, x) for x in v] for g, v in ex.items()}
    cells["CRYPTO"] += [cell(3, 2, 4), cell(2, 1, 4)]
    G, out = X.trades(cells), []
    for (g, c), t in sorted(G.items()):
        v = t.R * D
        m = v.groupby(t.tout.astype("datetime64[ns]").dt.to_period("M")).sum()
        out.append(f"{g} {X.name(c)} | " + Z.Q.hand(t)[1] + f" | total ${v.sum():,.0f}, without best 5 ${v.sum() - v.nlargest(5).sum():,.0f}")
        out.append("    without best 5 of each period $ " + X.st([(q := v[t.per == p]).sum() - q.nlargest(5).sum() for p in range(3)]) + " | " + " | ".join(f"{s} " + X.st([v[(t.sym == s) & (t.per == p)].mean() for p in range(3)]) for s in t.sym.unique())
                   + " | " + " | ".join(f"{k} " + X.st([v[(t.d == d) & (t.per == p)].mean() for p in range(3)]) for d, k in ((1, "buys"), (-1, "sells"))) + f" | average win ${v[v > 0].mean():.0f}, loss ${v[v <= 0].mean():.0f}")
    print("\n".join(out))
    (Z.OUT / "exact.txt").write_text("\n".join(out), encoding="utf-8")
