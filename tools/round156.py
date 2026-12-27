"""Round 156: fair value gap + liquidity + break of structure. Plan: results/ROUND156_PLAN.md
    python tools/round156.py SYM 5m,15m,...  -> results/round156/SYM_<tf>.pkl (one row per gap that was touched)"""
import pickle, sys, time
from pathlib import Path
SYM, TFS = sys.argv[1], sys.argv[2].split(",")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["x", SYM]
import numpy as np
import pandas as pd
import round151 as Z  # noqa: E402
U = Z.U
OUT = Z.V.ROOT / "results/round156"
MIN = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240}
DAYS = {"1m": 5, "3m": 5, "5m": 5, "15m": 10, "30m": 10, "1h": 30, "4h": 30}
TG = (1, 2, 3, 5)


def multi(m, j, px, d, dist, end):
    """R and exit minute for all targets at once: stop first if both in one minute, no target in the entry minute (same rules as round133.leg)."""
    st, a, w, left, out = px - d * dist, j, 240, list(TG), {}
    while a < end and left:
        b = min(end, a + w)
        sp = m.sp[a:b]
        bad, good = (m.l[a:b], m.h[a:b]) if d > 0 else (m.h[a:b] + sp, m.l[a:b] + sp)
        hs = bad <= st if d > 0 else bad >= st
        s = int(np.argmax(hs)) if hs.any() else 10 ** 9
        for tp in left[:]:
            lv = px + d * tp * dist
            ht = good >= lv if d > 0 else good <= lv
            if a == j:
                ht[0] = False
            k = int(np.argmax(ht)) if ht.any() else 10 ** 9
            if k < s:
                x = a + k
                out[tp] = (max(lv, m.o[x]) if d > 0 else min(lv, m.o[x] + sp[k])), x
                left.remove(tp)
        if s < 10 ** 9:
            x = a + s
            q = st if x == j else (min(st, m.o[x]) if d > 0 else max(st, m.o[x] + sp[s]))
            for tp in left:
                out[tp] = q, x
            left = []
        a, w = b, w * 3
    x = max(min(end, m.n - 1), j)
    for tp in left:
        out[tp] = m.o[x] + (m.sp[x] if d < 0 else 0), x
    return {tp: (((q - px) * d + m.swap(j, x, d, px)) / dist, x) for tp, (q, x) in out.items()}


def fill(m, d, lv, a, b):
    """first minute in a..b where a limit order at lv is filled -> (minute, price)"""
    while a < b:
        e = min(b, a + 480)
        hit = (m.l[a:e] + m.sp[a:e] <= lv) if d > 0 else (m.h[a:e] >= lv)
        if hit.any():
            j = a + int(np.argmax(hit))
            return j, (min(lv, m.o[j] + m.sp[j]) if d > 0 else max(lv, m.o[j]))
        a = e
    return None


def run(W, tf):
    m, B4, mn = W.m, W.B4, MIN[tf]
    b = U.bars(m, mn, max(1, mn // 3))
    at, cut, end, n = b["atr"], b["cut"], b["end"], b["nb"]
    E4 = np.where((B4["C"] > B4["E"][200]) & (B4["E"][20] > B4["E"][50]), 1, np.where((B4["C"] < B4["E"][200]) & (B4["E"][20] < B4["E"][50]), -1, 0))
    cap = np.timedelta64(DAYS[tf], "D")
    ny, rows, rng = pd.DatetimeIndex(m.t), [], np.random.default_rng(3)
    for d in (1, -1):
        c, o = d * b["C"], d * m.o[cut]
        h, l = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"])
        lo5, sl2, sh5 = Z.swing(-l, 5), Z.swing(-l, 2), Z.swing(h, 5)
        gap = np.flatnonzero((l[2:] - h[:-2]) >= .1 * np.nan_to_num(at[2:], nan=1e9)) + 2
        for i in gap[(gap > 300) & (gap < n - 5)]:
            top, bot, z = l[i], h[i - 2], min(i + 201, n - 1)
            t = l[i + 1:z] <= top
            if not t.any():
                continue
            t = i + 1 + int(np.argmax(t))                                   # first bar back in the gap
            p = sl2[np.searchsorted(sl2, i, "right"):np.searchsorted(sl2, t - 2)]   # swing lows after the gap, confirmed before bar t
            liq, state = np.nan, 0
            if len(p):
                state, liq = 1, l[p[-1]]
                for q in p[::-1]:                                          # the latest swing low followed by a break
                    if c[q + 1:t].max() > h[i:q + 1].max():
                        state, liq = 2, l[q]
                        break
            if state < 2 and (mn < 5 or (mn == 5 and rng.random() > .25)):   # controls: none on 1m / 3m, 1 in 4 on 5m
                continue
            s = lo5[min(np.searchsorted(lo5, i), np.searchsorted(lo5, t - 5)) - 1]   # known before bar t (only matters for state 0)
            if i - s > 200:
                continue
            org, a = l[s:i + 1].min(), at[t - 1]
            s2 = np.searchsorted(sh5, s) - 1
            r0 = dict(i=i, d=d, state=state, near=bool(liq - top <= a), leg=bool(h[i:t].max() > h[sh5[s2]]) if s2 >= 0 else False, top=d * top, bot=d * bot, liq=d * liq)
            ents = {}
            for nm, lv in (("L", top), ("M", (top + bot) / 2)):
                f = fill(m, d, d * lv, int(cut[t]), int(end[z - 1]))
                if f:
                    ents[nm] = f
            for u in range(t, min(t + 10, n - 1)):                         # close back out of the gap
                if c[u] < bot:
                    break
                if c[u] > top and c[u] > o[u]:
                    j = int(end[u])
                    if j < m.n - 1:
                        ents["C"] = j, m.o[j] + (m.sp[j] if d > 0 else 0)
                    break
            for nm, (j, px) in ents.items():
                k4 = np.searchsorted(B4["end"], j, "right") - 1
                if j >= m.n - 2 or k4 < 200:
                    continue
                r = dict(r0, ent=nm, j=j, t=m.t[j], px=px, E4=int(E4[k4]) * d, hr=ny[j].hour)
                en = int(np.searchsorted(m.t, m.t[j] + cap))
                for sn, base in (("O", org), ("G", bot)):
                    dist = max(d * px - (base - .1 * a), .5 * a)
                    r["dist" + sn] = dist
                    cost = .07 / dist if SYM == "GOLD" else 0
                    for tp, (R_, x) in multi(m, j, px, d, dist, max(en, j + 1)).items():
                        r[f"r{sn}{tp}"], r[f"x{sn}{tp}"] = R_ - cost, x
                rows.append(r)
    T = pd.DataFrame(rows).sort_values("j", kind="stable").reset_index(drop=True)
    pickle.dump(T, open(OUT / f"{SYM}_{tf}.pkl", "wb"))
    return T


if __name__ == "__main__":
    W = U.World(SYM)
    for tf in TFS:
        q = time.time()
        T = run(W, tf)
        L = T[T.ent == "L"]
        print(SYM, tf, "gaps touched", len(L), "full", int((L.state == 2).sum()), f"{time.time() - q:.0f}s", flush=True)
