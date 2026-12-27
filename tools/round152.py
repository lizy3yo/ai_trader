"""Round 152: liquidity sweep + inverse fair value gap, target the opposite swing. Plan: results/ROUND152_PLAN.md
    python tools/round152.py SYM [swing candles]  -> results/round152/SYM[_k].pkl"""
import heapq, json, pickle, sys, types
from pathlib import Path

SYM = sys.argv[1]
K = int(sys.argv[2]) if len(sys.argv) > 2 else 3
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import round143 as R  # noqa: E402

V, U, Q = R.V, R.U, R.Q
V.FILE = f"data/m1/{SYM.lower()}_m1.csv"
_econ = json.loads((V.ROOT / f"data/{SYM.lower()}_econ.json").read_text())
V.json = types.SimpleNamespace(loads=lambda _: _econ)
OUT = V.ROOT / "results/round152"
TF = {"5m": (5, 60, 1), "15m": (15, 240, 3), "1h": (60, 240, 10)}         # minutes, bigger chart, days a trade may last
TG = ("SWING", "BIG", "2R", "5R")


def swing(h, k):
    p, w = np.zeros(len(h), bool), np.lib.stride_tricks.sliding_window_view(h, 2 * k + 1)
    p[k:len(h) - k] = (w[:, k] > w[:, :k].max(1)) & (w[:, k] >= w[:, k + 1:].max(1))
    return np.flatnonzero(p)


def first_past(levels, x, lastbar):
    """levels = [(first bar it can be passed, last bar, price)]; x = lows (turned). -> [(bar, price)] first bar with x < price"""
    add, out, hp = sorted(levels), [], []
    a = 0
    xl = x.tolist()
    for n in range(lastbar):
        while a < len(add) and add[a][0] <= n:
            heapq.heappush(hp, (-add[a][2], add[a][1]))
            a += 1
        while hp and -hp[0][0] > xl[n]:
            p, e = heapq.heappop(hp)
            if n <= e:
                out.append((n, -p))
    return out


def nearest(levels, h):
    """for each bar the lowest untaken high known by its close"""
    add, hp, a, res, hl = sorted(levels), [], 0, np.full(len(h), np.nan), h.tolist()
    for n in range(len(hl)):
        while hp and hp[0] <= hl[n]:
            heapq.heappop(hp)
        while a < len(add) and add[a][0] <= n:                             # known from the close of this bar on
            if add[a][1] > hl[n]:
                heapq.heappush(hp, add[a][1])
            a += 1
        if hp:
            res[n] = hp[0]
    return res


def turned(m, b, d):
    return d * m.o[b["cut"]], (b["H"] if d > 0 else -b["L"]), (b["L"] if d > 0 else -b["H"]), d * b["C"]


def main():
    W = U.World(SYM)
    m, B4 = W.m, W.B4
    ny = pd.DatetimeIndex(m.t)
    hour = ny.hour.to_numpy()
    side = np.sign(B4["C"] - B4["E"][200]) * ((B4["C"] - B4["E"][200]) * (B4["E"][20] - B4["E"][50]) > 0)   # the 20/50's 4h trend, 0 = no clear trend
    big = {60: U.bars(m, 60, 20), 240: U.bars(m, 240, 80)}
    D = (ny + pd.Timedelta(hours=7)).normalize().to_numpy()
    s = np.r_[np.flatnonzero(np.r_[True, D[1:] != D[:-1]]), m.n]
    asia = (hour >= 19) | (hour < 3)
    q = np.r_[np.flatnonzero(np.r_[True, asia[1:] != asia[:-1]]), m.n]
    day = {d: [(int(s[a]), int(s[a + 1]) - 1, m.l[s[a - 1]:s[a]].min() if d > 0 else -m.h[s[a - 1]:s[a]].max()) for a in range(1, len(s) - 1) if s[a] - s[a - 1] >= 600] for d in (1, -1)}
    asi = {d: [(int(q[a + 1]), int(q[a + 2]) - 1, m.l[q[a]:q[a + 1]].min() if d > 0 else -m.h[q[a]:q[a + 1]].max()) for a in range(len(q) - 2) if asia[q[a]] and q[a + 1] - q[a] >= 240] for d in (1, -1)}
    rows, rng = [], np.random.default_rng(152)
    for tf, (mins, bm, days) in TF.items():
        b = U.bars(m, mins, max(1, mins // 3))
        nb, end, at = b["nb"], b["end"], b["atr"]
        k4 = np.searchsorted(B4["end"], end, "right") - 1
        tobar = lambda j: int(np.searchsorted(b["cut"], j, "left"))        # first bar that starts at or after minute j  # noqa: E731
        for d in (1, -1):
            o, h, l, c = turned(m, b, d)
            lo, hi = swing(-l, K), swing(h, K)
            lev = {"OWN": [(int(i) + K + 1, int(i) + 500, l[i]) for i in lo]}
            ups = {"SWING": [(int(i) + K, h[i]) for i in hi]}
            for name, bb in (("H1", 60), ("H4", 240)):
                if bb <= mins:
                    continue
                g = big[bb]
                _, H, L, _ = turned(m, g, d)
                lev[name] = [(tobar(g["end"][i + K]), tobar(g["end"][min(i + 200, g["nb"] - 1)]), L[i]) for i in swing(-L, K)]
                if bb == bm:
                    ups["BIG"] = [(int(np.searchsorted(end, g["end"][i + K], "left")), H[i]) for i in swing(H, K)]
            lev["DAY"] = [(tobar(a), tobar(z), p) for a, z, p in day[d]]
            lev["ASIA"] = [(tobar(a), tobar(z), p) for a, z, p in asi[d]]
            # a bearish gap at bar n: h[n] < l[n-2]; broken by the first close above l[n-2]
            gp = np.flatnonzero(h[2:] < l[:-2]) + 2
            inv = {}
            for n, p in zip(gp.tolist(), l[gp - 2].tolist()):
                z = np.flatnonzero(c[n + 1:n + 21] > p)
                if len(z):
                    i = n + 1 + int(z[0])
                    inv[i] = max(inv.get(i, -1e18), p)
            isinv = np.zeros(nb + 20, bool)
            isinv[list(inv)] = True
            sig = {}
            for kind, L in lev.items():
                for s0, p in first_past(L, l, nb):
                    for i in np.flatnonzero(isinv[s0:s0 + 13]):
                        i += s0
                        if c[i] > p:
                            sig[kind, i] = min(sig.get((kind, i), 1e18), l[s0:i + 1].min())
                            break
            alli = np.array(sorted(inv))
            alli = alli[(alli > 300) & (alli < nb - 1)]
            for i in rng.choice(alli, min(len(alli), 5000), False):
                sig["NONE", int(i)] = l[i - 11:i + 1].min()
            near = {k: nearest(v, h) for k, v in ups.items()}
            memo = {}
            for (kind, i), ext in sig.items():
                if i < 300 or i >= nb - 1 or k4[i] < 260 or not at[i] > 0 or end[i] >= m.n - 2:
                    continue
                for ent in ("NOW", "RETEST") if kind != "NONE" else ("NOW",):
                    for stp in ("SWEEP", "ATR"):
                        key = (i, ext, ent, stp)
                        if key not in memo:
                            j = int(end[i])
                            px = d * (m.o[j] + (m.sp[j] if d > 0 else 0))
                            if ent == "RETEST":
                                z = int(end[min(i + 12, nb - 1)])
                                lim = inv[i]
                                see = (m.l[j:z] + m.sp[j:z]) if d > 0 else -m.h[j:z]
                                f = np.flatnonzero(see <= lim)
                                if not len(f):
                                    memo[key] = None
                                    continue
                                j0, j = j, j + int(f[0])
                                px = min(lim, d * (m.o[j] + (m.sp[j] if d > 0 else 0)))
                                top = (m.h[j0:j] if d > 0 else -(m.l[j0:j] + m.sp[j0:j])).max(initial=-1e18)
                            stop = ext - .1 * at[i] if stp == "SWEEP" else l[i] - at[i]
                            dist = max(px - stop, .25 * at[i])
                            last = min(int(np.searchsorted(m.t, m.t[j] + np.timedelta64(days, "D"))), m.n - 1)
                            z = dict(j=j, dist=dist, px=d * px)
                            for tg in TG:
                                rr = float(tg[0]) if tg[1:] == "R" else (near[tg][i] - px) / dist
                                if not rr > .1 or (ent == "RETEST" and top >= px + rr * dist):
                                    z["r" + tg], z["x" + tg], z["q" + tg] = np.nan, -1, np.nan
                                else:
                                    z["r" + tg], z["x" + tg] = Q.trade(m, j, d * px, d, dist, max(last, j + 1), rr, ("", None, None))
                                    z["q" + tg] = rr
                            memo[key] = z
                        z = memo[key]
                        if z is not None:
                            rows.append(dict(tf=tf, kind=kind, i=i, d=d, ent=ent, stp=stp, tr=int(side[k4[i]] * d), **z))
        print(SYM, tf, len(rows), flush=True)
    T = pd.DataFrame(rows)
    T["t"], T["hr"] = m.t[T.j], hour[T.j]
    for c_ in ("tf", "kind", "ent", "stp"):
        T[c_] = T[c_].astype("category")
    pickle.dump(T.sort_values("j", kind="stable").reset_index(drop=True), open(OUT / f"{SYM}{'' if K == 3 else f'_{K}'}.pkl", "wb"))


if __name__ == "__main__":
    main()
