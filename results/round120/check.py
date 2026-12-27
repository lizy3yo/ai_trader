"""Round 120 check: rebuild levels and candle entries from raw minutes that existed BEFORE the entry, and compare with the tool."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round120 as Q
U, R = Q.U, Q.R


def one(sym):
    W = U.World(sym); m = W.m; V = np.asarray(R.R28.R6.load_min(sym)["v"], float); typ = (m.h + m.l + m.c) / 3
    n = {"POC": 0, "MID": 0}; bad = {"POC": 0, "MID": 0}; late = 0; hi_bad = 0; touch = 0
    for d in (1, -1):
        for lv, j0, v, high, low, a in Q.legs(W, V, d):
            v, high, low = d * v, d * high, d * low
            # leg low = last minute before the touch at that price; leg high = first minute after it at that price
            lo = m.l if d > 0 else m.h; hi = m.h if d > 0 else m.l
            w0 = max(0, j0 - 400000)
            p = np.flatnonzero(np.isclose(lo[w0:j0], low, rtol=0, atol=1e-9))
            if not len(p): late += 1; continue
            ok = False
            for s in p[::-1][:40]:
                s += w0
                q = np.flatnonzero(np.isclose(hi[s:j0], high, rtol=0, atol=1e-9))
                if not len(q): continue
                e = s + q[0]
                if lv == "MID": x = (low + high) / 2
                else:
                    z = np.maximum(np.floor(d * (typ[s:e + 1] - low) / (a / 20)), 0).astype(int)
                    x = low + d * (np.bincount(z, V[s:e + 1]).argmax() + 0.5) * a / 20
                if abs(x - v) < 1e-6 * abs(v): ok = True; break
            n[lv] += 1; bad[lv] += not ok
            f = m.l[j0] + m.sp[j0] <= v + 1e-9 if d > 0 else m.h[j0] >= v - 1e-9
            touch += not f
    # candles from the raw minutes
    cb = cn = 0
    for tf, k in (("15m", 15), ("1h", 60)):
        b = W.low(tf); O = m.o[b["cut"]]; rng = np.random.default_rng(1); c = {d: Q.candle(b, O, d) for d in (1, -1)}
        for i in rng.integers(500, b["nb"] - 1, 1500):
            s0, s1, e1 = int(b["cut"][i - 1]), int(b["cut"][i]), int(b["end"][i]); e0 = int(b["end"][i - 1])
            po, pc, ph, pl = m.o[s0], m.c[e0 - 1], m.h[s0:e0].max(), m.l[s0:e0].min(); o, cl = m.o[s1], m.c[e1 - 1]
            want = {(1, "COLOR"): cl > o, (1, "CLOSE"): cl > ph, (1, "ENGULF"): cl > o and pc < po and cl >= po and o <= pc,
                    (-1, "COLOR"): cl < o, (-1, "CLOSE"): cl < pl, (-1, "ENGULF"): cl < o and pc > po and cl <= po and o >= pc}
            for (d, x), y in want.items(): cn += 1; cb += bool(c[d][x][i]) != bool(y)
    return f"{sym}: POC levels {n['POC']}, wrong {bad['POC']} | MID {n['MID']}, wrong {bad['MID']} | leg low not in the past {late} | price did not reach the level {touch} | candles checked {cn}, wrong {cb}"


if __name__ == "__main__":
    with Pool(2) as p: L = p.map(one, ["GOLD", "EURUSD", "BTCUSD"], chunksize=1)
    print("\n".join(L)); Path(__file__).with_name("check.txt").write_text("\n".join(L), encoding="utf-8")
