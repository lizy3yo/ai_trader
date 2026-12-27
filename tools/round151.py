"""Round 151: the user's 20/50 entry on zones. Plan: results/ROUND151_PLAN.md
    python tools/round151.py SYM [width]  -> results/round151/SYM[_width].pkl: every candle entry (trend + red + close past the wick), its R at 2/3/5, and which zones it came from"""
import json, pickle, sys, types
from pathlib import Path

SYM = sys.argv[1]
WID = float(sys.argv[2]) if len(sys.argv) > 2 else .25
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import round143 as R  # noqa: E402

V, U, Q, F = R.V, R.U, R.Q, R.F
V.FILE = f"data/m1/{SYM.lower()}_m1.csv"
_econ = json.loads((V.ROOT / f"data/{SYM.lower()}_econ.json").read_text())
V.json = types.SimpleNamespace(loads=lambda _: _econ)          # round 142's loader reads gold unless told otherwise
OUT = V.ROOT / "results/round151"
ETF = ("15m", "30m", "1h")


def swing(h, k=3):
    """bars that are swing highs (known k bars later)"""
    p, w = np.zeros(len(h), bool), np.lib.stride_tricks.sliding_window_view(h, 2 * k + 1)
    p[k:len(h) - k] = (w[:, k] > w[:, :k].max(1)) & (w[:, k] >= w[:, k + 1:].max(1))
    return np.flatnonzero(p)


def zones(m, d, tf, mins, W):
    """{kind: [(known minute, last minute, lo, hi)]} with prices turned so that every trade is a buy"""
    b = U.bars(m, mins, mins // 3)
    o, c, at, end, n = d * m.o[b["cut"]], d * b["C"], b["atr"], b["end"], b["nb"]
    h, l = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"])
    Z = {k + tf: [] for k in ("SRs", "SRf", "SR3", "SD", "SDb", "FVG")} | ({k + tf: [] for k in ("F38", "F50", "F62")} if mins >= 60 else {})
    life = lambda i: int(end[min(i + 200, n - 1)])  # noqa: E731
    add = lambda k, i, lo, hi: Z[k + tf].append((int(end[i]), life(i), lo, hi))  # noqa: E731
    sh, sl = swing(h), swing(-l)
    for i in sl:
        if at[i + 3] > 0:
            add("SRs", i + 3, l[i] - WID * at[i + 3], l[i] + WID * at[i + 3])
    for i in sh:
        q = np.flatnonzero(c[i + 4:i + 204] > h[i])
        if len(q) and at[i + 4 + q[0]] > 0:
            j = i + 4 + q[0]
            add("SRf", j, h[i] - WID * at[j], h[i] + WID * at[j])
    P = sorted([(i, h[i]) for i in sh] + [(i, l[i]) for i in sl])
    pi, pv = np.array([x for x, _ in P]), np.array([x for _, x in P])
    for a in range(2, len(pi)):
        i, s = pi[a], np.searchsorted(pi, pi[a] - 200)
        near = pv[s:a + 1][np.abs(pv[s:a + 1] - pv[a]) <= WID * at[i + 3]] if at[i + 3] > 0 else []
        if len(near) >= 3:
            add("SR3", i + 3, near.mean() - WID * at[i + 3], near.mean() + WID * at[i + 3])
    lastsh = np.full(n, np.nan)
    lastsh[np.minimum(sh + 3, n - 1)] = h[sh]
    lastsh = pd.Series(lastsh).ffill().to_numpy()
    for i in np.flatnonzero((c < o) & (at > 0) & (np.arange(n) < n - 4)):
        up = np.flatnonzero(c[i + 1:i + 4] - h[i] >= 1.5 * at[i])
        if len(up):
            j = i + 1 + up[0]
            add("SD", j, l[i], h[i])
            if c[j] > lastsh[j] >= c[i]:
                add("SDb", j, l[i], h[i])
    for i in np.flatnonzero(l[2:] - h[:-2] >= .25 * np.nan_to_num(at[2:], nan=1e9)) + 2:
        add("FVG", i, h[i - 2], l[i])
    if mins >= 60:
        for i in sh:                                                       # a leg: last swing low -> this swing high
            q = sl[sl < i]
            if not len(q) or not at[i + 3] > 0:
                continue
            lo = l[q[-1]:i + 1].min()
            g = h[i] - lo
            if g < 3 * at[i + 3]:
                continue
            nh = np.flatnonzero(h[i + 4:i + 204] > h[i])                   # the leg is over at a new high
            e = int(end[i + 4 + nh[0]]) if len(nh) else life(i + 3)
            for k, a, z in (("F38", .382, .5), ("F50", .5, .618), ("F62", .618, .786)):
                Z[k + tf].append((int(end[i + 3]), e, h[i] - z * g, h[i] - a * g))
    return Z


def levels(m, d, b1):
    """yesterday, last week, Asia, round numbers: the level counts as support only while price has been above it"""
    ny = pd.DatetimeIndex(m.t)
    D = (ny + pd.Timedelta(hours=7)).normalize()
    k1 = np.searchsorted(b1["end"], np.arange(m.n), "right") - 1
    A = lambda j: b1["atr"][k1[j]] if k1[j] >= 14 else np.nan  # noqa: E731
    Z = {"DAY": [], "WEEK": [], "ASIA": [], "ROUND": []}

    def put(k, s, e, *lv):
        w = WID * A(s)
        if np.isfinite(w) and w > 0:
            Z[k] += [(s, e, d * v - w, d * v + w) for v in lv]
    for k, key in (("DAY", D.to_numpy()), ("WEEK", D.to_period("W").start_time.to_numpy())):
        s = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        s = np.r_[s, m.n]
        for a in range(1, len(s) - 1):
            if s[a] - s[a - 1] >= 600:
                put(k, int(s[a]), int(s[a + 1] - 1), m.h[s[a - 1]:s[a]].max(), m.l[s[a - 1]:s[a]].min())
    hr = ny.hour.to_numpy()
    asia = (hr >= 19) | (hr < 3)
    s = np.r_[np.flatnonzero(np.r_[True, asia[1:] != asia[:-1]]), m.n]
    for a in range(len(s) - 2):
        if asia[s[a]] and s[a + 1] - s[a] >= 240:
            put("ASIA", int(s[a + 1]), int(s[a + 2] - 1), m.h[s[a]:s[a + 1]].max(), m.l[s[a]:s[a + 1]].min())
    p = m.o[0]
    s = np.r_[np.flatnonzero(np.r_[True, D.to_numpy()[1:] != D.to_numpy()[:-1]]), m.n]
    for a in range(len(s) - 1):                                            # a round step close to 1-3 daily ranges
        w = A(s[a])
        if np.isfinite(w) and w > 0:
            raw = 8 * w
            step = min((x * 10.0 ** e for e in range(-5, 5) for x in (1, 2.5, 5)), key=lambda x: abs(np.log(x / raw)))
            p = m.o[s[a]]
            put("ROUND", int(s[a]), int(s[a + 1] - 1), *(step * (np.floor(p / step) + np.arange(-1, 3))))
    return Z


def mark(b, o, c, cand, Z, reset):
    """for every entry candle: 0 no zone of this kind, 1 later visit, 2 first visit"""
    out, bot, end = np.zeros(len(cand), np.int8), np.minimum(o, c), b["end"]
    pull = cand - 1                                                        # the red candle
    for s, e, lo, hi in Z:
        x0, x1 = int(np.searchsorted(end, s, "left")), int(np.searchsorted(end, e, "right"))   # candles closed while the zone is known
        a, z = np.searchsorted(cand, (x0 + 2, x1))
        if a >= z:
            continue
        p = pull[a:z]
        q = np.flatnonzero((bot[p] <= hi) & (bot[p] >= lo))
        if not len(q):
            continue
        seg = bot[x0:x1]
        above, dead = seg > hi, seg < lo
        for g in q:
            i = cand[a + g] - x0                                           # entry candle inside the segment
            if dead[i]:
                continue
            k = np.flatnonzero(dead[:i + 1])
            if len(k) and not reset and above[:k[-1]].any():
                break
            f = k[-1] + 1 if len(k) else 0
            u = np.flatnonzero(above[f:i - 1])                             # a whole body beyond the zone before the red candle
            if not len(u):
                continue
            w = ~above[f + u[0]:i]
            v = int((w & ~np.r_[False, w[:-1]]).sum())
            out[a + g] = max(out[a + g], 2 if v == 1 else 1)
    return out


if __name__ == "__main__":
    W = U.World(SYM)
    m, B4 = W.m, W.B4
    b1 = U.bars(m, 60, 20)
    side, rows = np.sign(B4["C"] - B4["E"][200]), []
    ZZ = {d: {k: v for tf, mn in (("_15m", 15), ("_1h", 60), ("_4h", 240)) for k, v in zones(m, d, tf, mn, W).items()} | levels(m, d, b1) for d in (1, -1)}
    print(SYM, "zones", {k: len(v) for k, v in ZZ[1].items()}, flush=True)
    for tf in ETF:
        b = W.low(tf)
        O, k4 = m.o[b["cut"]], b["k4"]
        t = m.t[np.minimum(b["end"], m.n - 1)]
        ok = b["ok"] & (np.arange(b["nb"]) < b["nb"] - 1) & (b["end"] < m.n - 1)
        for d in (1, -1):
            nx = np.r_[F.next_true(side != d), B4["nb"]]
            o, c, h = d * O, d * b["C"], (b["H"] if d > 0 else -b["L"])
            live = ok & (side == d)[k4] & (d * (B4["E"][20] - B4["E"][50])[k4] > 0)
            cand = np.flatnonzero(live & R.bk(c < o) & (c > o) & (c > R.bk(h)))
            own = R.signals(b, O, d, live)["OLD"]
            K = {k: mark(b, o, c, cand, z, k in ("DAY", "WEEK", "ASIA", "ROUND")) for k, z in ZZ[d].items()}
            ea = d * (b["E"][20] - b["E"][50]) > 0
            for n, i in enumerate(cand):
                j = int(b["end"][i])
                px, at = m.o[j] + (m.sp[j] if d > 0 else 0), b["atr"][i]
                dist = max((px - (b["L"][i] - at)) if d > 0 else (b["H"][i] + at - px), .5 * at)
                end = min(int(np.searchsorted(m.t, m.t[j] + U.CAP)), m.n - 1, max(int(np.r_[B4["end"], m.n - 1][nx[min(k4[i] + 1, B4["nb"])]]), j + 1))
                r = {}
                for tp in (2, 3, 5):
                    r[f"r{tp}"], r[f"x{tp}"] = Q.trade(m, j, px, d, dist, end, tp, ("", None, None))
                rows.append(dict(tf=tf, i=int(i), d=d, j=j, t=t[i], px=px, dist=dist, own=bool(own[i]), ema=bool(ea[i]), **r, **{k: v[n] for k, v in K.items()}))
        print(SYM, tf, len(rows), flush=True)
    T = pd.DataFrame(rows).sort_values(["tf", "j"]).reset_index(drop=True)
    pickle.dump(T, open(OUT / f"{SYM}{'' if WID == .25 else f'_{WID}'}.pkl", "wb"))
