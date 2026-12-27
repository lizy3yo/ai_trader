"""Round 143: does the candle colour matter? Old rule against the same rule without the colour of the entry candle / of the pullback candle. python results/round143/colour.py"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np
bk, last, Z = R.bk, R.last, R.Z
def signals(b, O, d, live):
    f, w, o, c, h = d * b["E"][20], d * b["E"][50], d * O, d * b["C"], (b["H"] if d > 0 else -b["L"])
    n, bot, up = np.arange(b["nb"]), np.minimum(o, c), f > w; x, off = last(Z.T.S.X.crosses(up) & b["ok"]), last(~up)
    away, part = last(up & (bot > f)), last(bot < w)
    base = live & (x >= 0) & (off <= x) & (n - 1 > x) & (bk(away, 2) >= x) & (part <= x) & bk(bot <= f) & (c > bk(h)); red, green = bk(c < o), c > o
    return {"OLD": base & red & green, "ANYENTRY": base & red, "ANYPULL": base & green, "ANYBOTH": base}
R.signals = signals; W = R.U.World("GOLD"); T = R.run(W, "15m")
for k in ("OLD", "ANYENTRY", "ANYPULL", "ANYBOTH"): print(int(T[k].sum()), "signals", R.line(k, R.book(T, k)))
q = T[T.ANYPULL & ~T.OLD]; print("extra signals after a pullback candle of the other colour:", len(q), "wins %.0f%%" % (100 * (q.r > 0).mean()), "$%.1f a trade at 33" % q.r.mean())
