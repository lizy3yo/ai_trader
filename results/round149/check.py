"""Second calculation from the minutes with separate plain loops: TJR2 reading A (US100 with US500) and the ICT Silver Bullet 10:00, 1m, both stops, 2R.
Also November's own TJR function against the fast copy. python results/round149/check.py tjr2|ict SYM | nov SYM"""
import pickle, sys; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1] / "tools"), str(H.parents[1])]
import numpy as np, pandas as pd, round149 as Z
mode, s = sys.argv[1:3]; N = 260
def raw(s):
    W = Z.load(s); D = {}; a = int(np.searchsorted(W["t"], W["t"][-1] - (N * 7 // 5 + 12) * 1440))
    for t, *v in zip(W["t"][a:].tolist(), *(W[k][a:].tolist() for k in ("o", "h", "l", "c", "sp"))): D[t] = tuple(v)
    return D
def agg(D, x, y):
    v = [D[t] for t in range(x, y) if t in D]
    return (max(q[1] for q in v), min(q[2] for q in v), len(v), v[-1][3], v[0][0]) if v else None
def swing(B, i, w, k):                                                    # last swing high (w=0) / low (w=1) confirmed at bar i
    f = max if w == 0 else min
    for j in range(i - k, k - 1, -1):
        if B[j][w] == f(B[j + z][w] for z in range(-k, k + 1)): return B[j][w]
def brk(B, i, side, k, gap):                                              # B = [(high, low, close)]
    c, p = B[i][2], B[i - 1][2]; v = swing(B, i - 1, 0 if side > 0 else 1, k)
    if v is not None and (c - v) * side > 0: return True
    if gap:
        for j in range(i - 12, i):
            if side > 0 and B[j][0] < B[j - 2][1] and c > B[j - 2][1] >= p: return True
            if side < 0 and B[j][1] > B[j - 2][0] and c < B[j - 2][0] <= p: return True
    return False
def out(D, x, d, side, en, risk, rr):
    r = None
    for t in range(x, d + 960):
        if t not in D: continue
        o, h, l, c, sp = D[t]; lo, hi, op, r = (l, h, o, c) if side > 0 else (l + sp, h + sp, o + sp, c + sp); st = en - side * risk
        if (lo <= st if side > 0 else hi >= st): return ((min(st, op) if side > 0 else max(st, op)) - en) * side / risk
        if (hi >= en + rr * risk if side > 0 else lo <= en - rr * risk): return rr
    return (r - en) * side / risk
def lev(D, d, tv):
    L = []; add = lambda x, y, n: (lambda g: L.extend(((-1, g[0], y), (1, g[1], y))) if g and g[2] >= n else None)(agg(D, x, y))
    add(d - 300, d + 180, 60); add(d + 180, d + 570, 60); p = d - (3 if (d // 1440 + 3) % 7 == 0 else 1) * 1440; add(p + 570, p + 960, 200)
    for sp in (60, 240):
        for q in range(-360, 960, sp): add(d + q, d + q + sp, sp // 2)
    ev = []
    for side, px, y in L:
        for t in range(y, d + 660):
            if t in D and (D[t][1] > px if side < 0 else D[t][2] < px):
                if t >= d + 570: ev.append((t, side))
                break
    return ev
if mode == "tjr2":
    D, P = raw(s), raw("US500Cash" if s == "US100Cash" else "US100Cash"); T = pickle.load(open(H / f"tjr2_{s}.pkl", "rb")); T = T[(T["read"] == "A") & (T.target == "2R")].set_index("t"); mx = max(D) // 1440; days = [d * 1440 for d in range(mx - N * 7 // 5, mx) if (d + 3) % 7 <= 4]
    def five(X, x, y): return [(t + 5, g) for t in range(x, y, 5) for g in [agg(X, t, t + 5)] if g]
    def trend(X, now):                                                    # last 5m swing break of the partner
        b = five(X, now // 5 * 5 - 5 * 700, now // 5 * 5); B = [(g[0], g[1], g[3]) for _, g in b]
        for i in range(len(B) - 1, 30, -1):
            if brk(B, i, 1, 2, False): return 1
            if brk(B, i, -1, 2, False): return -1
    mine = {}
    for d in days:
        if sum(t in D for t in range(d + 570, d + 960)) < 300 or sum(t in D for t in range(d - 360, d + 570)) < 200: continue
        ev = lev(D, d, 0) + (lev(P, d, 0) if sum(t in P for t in range(d + 570, d + 960)) >= 300 else [])
        if not ev: continue
        b5 = five(D, d - 700, d + 660); E = [e for e, _ in b5]; F = [(g[0], g[1], g[3]) for _, g in b5]; M = [t for t in range(d + 480, d + 662) if t in D]; G = [D[t][1:4] for t in M]; two = {1: None, -1: None}; back = {1: None, -1: None}
        for i, t in enumerate(M):
            if t < d + 570 or t >= d + 660 or i + 1 >= len(M): continue
            e = 0
            if t + 1 in E:
                q = E.index(t + 1); e = 1 if brk(F, q, 1, 2, True) else -1 if brk(F, q, -1, 2, True) else 0
                if e:
                    new = two[e] is None and any(x <= t and z == e for x, z in ev)
                    if new: two[e], back[e] = i, None
                    two[-e] = back[-e] = None
            hit = None
            for z in (1, -1):
                if two[z] is None or two[z] == i: continue
                if back[z] is None:
                    if brk(G, i, -z, 2, True): back[z] = i
                    continue
                if not brk(G, i, z, 2, True) or M[i + 1] >= d + 660 or trend(P, t + 1) != z: continue
                r = range(two[z] + 1, i + 1); pk = max(r, key=lambda u: (G[u][0] if z > 0 else -G[u][1], -u)); pk = min(pk, back[z]); ex = min(G[u][1] for u in range(pk, i + 1)) if z > 0 else max(G[u][0] for u in range(pk, i + 1))
                o, *_, sp = D[M[i + 1]]; en = o + (sp if z > 0 else 0); risk = (en - ex) if z > 0 else ex + sp - en
                if risk > sp: hit = (M[i + 1], z, en, risk); break
            if hit: mine[hit[0]] = (hit[1], out(D, hit[0], d, hit[1], hit[2], hit[3], 2)); break
    T = T[(T.index >= days[0]) & (T.index < days[-1] + 1440)]; both = [t for t in mine if t in T.index]
    print(s, "TJR2 A:", len(T), "trades, second calculation", len(mine), "| same minute", len(both), "same side and result", sum(mine[t][0] == T.side[t] and abs(mine[t][1] - T.R[t]) < 1e-6 for t in both))
if mode == "ict":
    D = raw(s); T = pickle.load(open(H / f"{s}.pkl", "rb")); T = T[(T.model == "SB10") & (T.tf == 1) & (T.target == "2R")]; mx = max(D) // 1440; days = [d * 1440 for d in range(mx - N * 7 // 5, mx) if (d + 3) % 7 <= 4]; mine = {}
    for d in days:
        g = agg(D, d + 540, d + 600)
        if not g or g[2] <= 20 or sum(t in D for t in range(d + 600, d + 660)) < 48: continue
        sw = next(((t, -1 if D[t][1] > g[0] else 1) for t in range(d + 600, d + 660) if t in D and (D[t][1] > g[0] or D[t][2] < g[1])), None)
        if not sw: continue
        M = [t for t in range(d + 480, d + 660) if t in D]; B = [D[t][1:4] for t in M]; i0 = M.index(sw[0]); z = sw[1]
        for i in range(i0, len(M)):
            v = swing(B, i - 1, 0 if z > 0 else 1, 2)
            if (B[i][2] - v) * z <= 0: continue
            f = next(((a, j) for a in (i, i + 1) if a < len(M) for j in range(a, max(i0, 1), -1) if (B[j][1] > B[j - 2][0] if z > 0 else B[j][0] < B[j - 2][1])), None)
            if f:
                a, j = f; near, far = (B[j][1], B[j - 2][1]) if z > 0 else (B[j][0], B[j - 2][0])
                for u in range(a + 1, len(M)):
                    o, h, l, c, sp = D[M[u]]
                    if (l + sp <= near) if z > 0 else (h >= near):
                        en = min(near, o + sp) if z > 0 else max(near, o); ex = min(B[q][1] for q in range(i0, u + 1)) if z > 0 else max(B[q][0] for q in range(i0, u + 1))
                        for nm, st in (("gap", far), ("sweep", ex)):
                            risk = en - st if z > 0 else st + sp - en
                            if risk > 0 and risk >= sp: mine[M[u], nm] = (z, out(D, M[u], d, z, en, risk, 2))
                        break
            break
    T = T[(T.t >= days[0]) & (T.t < days[-1] + 1440)]; K = {(int(r.t), r.stop): r for r in T.itertuples()}; both = [q for q in mine if q in K]
    print(s, "ICT SB10 1m:", len(K), "trades, second calculation", len(mine), "| same minute and stop", len(both), "same side and result", sum(mine[q][0] == K[q].side and abs(mine[q][1] - K[q].R) < 1e-6 for q in both))
if mode == "nov":
    import tjr_test as J
    W = Z.load(s); a = int(np.searchsorted(W["t"], W["t"][-1] - 75 * 1440)); f = pd.DataFrame({"ny": W["t"][a:].astype("datetime64[m]"), **{k: W[q][a:] for k, q in (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c"))}})
    for k in ("open", "high", "low", "close"): f["a" + k] = f[k] + W["sp"][a:]
    f["day"] = f.ny.dt.normalize(); f["mins"] = f.ny.dt.hour * 60 + f.ny.dt.minute; J.to_ny = lambda d: d; tr, _ = J.run_market(f); old = {pd.Timestamp(x["ny"]): (x["dir"], round(x["risk"], 6), round(x["liq_R"], 4)) for x in tr if pd.Timestamp(x["ny"]).dayofweek < 5}
    new = {}
    for d, Dd, eve, _ in Z.split(W):
        x = Z.tjr(Dd, eve)
        if x and d * 1440 > W["t"][a] + 2880: new[pd.Timestamp(np.datetime64(d * 1440 + int(Dd[0][x[0]]), "m"))] = (x[1], round(x[3], 6), round(x[4], 4))
    old = {k: v for k, v in old.items() if k >= min(new)}; print(s, "November's TJR code:", len(old), "trades, fast copy", len(new), "| identical", sum(old.get(k) == v for k, v in new.items()), "| different", {k: (old.get(k), new.get(k)) for k in set(old) | set(new) if old.get(k) != new.get(k)})
