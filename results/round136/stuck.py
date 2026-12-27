"""Round 136: trade by trade path of $100 at 0.01 lot, 1:100, in the years it got stuck. python results/round136/stuck.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round136 as Z
E = Z.E

if __name__ == "__main__":
    with Pool(2) as p: D = E.gather(p.map(Z.job, [("GOLD", "15m", k, 1) for k in range(2)]))
    t, S = D["GOLD", "15m", 1]; W = E.U.World("GOLD"); m, b = W.m, W.low("15m"); now = m.c[-1]; hr = pd.DatetimeIndex(t.tin).hour; full, scale = t.chk.copy(), None
    for name, end in (("long", 12), ("short", 10)):
        t["chk"] = full & (hr < end); d = E.book(t, S["Z", "CLOSE"], 5, True).sort_values("j"); i, s, j, r = d.i.to_numpy(), d.d.to_numpy(), d.j.to_numpy(), d.r5.to_numpy()
        px = m.o[j] + np.where(s > 0, m.sp[j], 0); at = b["atr"][i]; q = np.maximum(np.where(s > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at) / px; tin = pd.DatetimeIndex(d.tin)
        scale = scale or np.median(q[tin >= "2025-11-01"]) / np.median(q); f = q * now * scale
        for y in (2019, 2023, 2025):
            B, out, hit = 100, [], ""
            for a, u, w in zip(tin[tin.year == y], (r * f)[tin.year == y], f[tin.year == y]):
                if not hit and B < w + now / 100: hit = f" <<< STUCK: needs {now / 100:.0f}+{w:.0f}"; out.append(hit)
                B += u; out.append(f"{a:%b%d} stop {w:.0f} {u:+.0f}={B:.0f}")
            print(name, y, " | ".join(out))
