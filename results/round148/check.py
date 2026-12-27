"""Second calculation of BREAK1M and ENGULF (2R) from the raw minutes, plain loops, own code. python results/round148/check.py GOLD"""
import io, pickle, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; s = sys.argv[1]; res = pickle.load(open(H / f"{s}.pkl", "rb"))[0]
f = open(H.parents[1] / f"data/m1/{s.lower()}_m1.csv", "rb"); f.seek(-40_000_000, 2); L = f.read().decode().split("\n")[1:-1]
A, N = ZoneInfo("Europe/Athens"), ZoneInfo("America/New_York"); D = defaultdict(dict); off = {}
for x in L:
    p = x.split(","); hr = p[0][:13]
    if hr not in off:
        t = datetime.strptime(hr, "%Y-%m-%d %H").replace(tzinfo=A); off[hr] = t.astimezone(N).replace(tzinfo=None)
    n = off[hr] + timedelta(minutes=int(p[0][14:16])); k = n.hour * 60 + n.minute
    if 570 <= k < 960: D[n.date()][k] = tuple(map(float, p[1:5]))
days = sorted(D)[1:]
def find(b, mode):
    K = sorted(b); a = [k for k in K if k < 575]; r = [k for k in K if k >= 575]
    if len(a) != 5 or len(K) < 300: return None
    hi, lo = max(b[k][1] for k in a), min(b[k][2] for k in a)
    for q in range(2, len(r)):
        if r[q] >= 660: return None
        z = [b[r[q - 2]], b[r[q - 1]], b[r[q]]]
        if mode == "BREAK1M":
            if z[2][3] > hi: return r[q + 1], 1, min(v[2] for v in z)
            if z[2][3] < lo: return r[q + 1], -1, max(v[1] for v in z)
            continue
        up = z[2][2] > z[0][1] and any(v[3] > hi for v in z); dn = z[2][1] < z[0][2] and any(v[3] < lo for v in z)
        if not (up or dn): continue
        back, e = False, None
        for w in range(q + 1, len(r) - 1):
            if r[w] >= 660: return None
            o, h, l, c = b[r[w]]; pv = b[r[w - 1]]
            if up:
                e = l if e is None else min(e, l); back = back or l <= z[2][2]
                if c < z[0][2]: return None
                if back and c > pv[1] and c > o: return r[w + 1], 1, e
            else:
                e = h if e is None else max(e, h); back = back or h >= z[2][1]
                if c > z[0][1]: return None
                if back and c < pv[2] and c < o: return r[w + 1], -1, e
        return None
for mode in ("BREAK1M", "ENGULF"):
    t = res[mode, 2]; T = {x.ny.date(): x for x in t.itertuples() if x.ny.date() in set(days)}; same = win = tot = none = 0
    for d in days:
        g = find(D[d], mode); x = T.get(d)
        if g is None or x is None: none += (g is None) != (x is None); continue
        tot += 1; e, side, stop = g; op = D[d][e][0]
        same += side == x.side and e == x.ny.hour * 60 + x.ny.minute
        sp = x.entry - op if side > 0 else x.cost_R * (stop - op) / (1 - x.cost_R); en = op + sp if side > 0 else op; st = stop if side > 0 else stop + sp; tg = en + side * 2 * abs(en - st); out = None
        for k in sorted(D[d]):
            if k < e: continue
            _, h, l, c = D[d][k]
            if (l <= st if side > 0 else h + sp >= st): out = -1; break
            if (h >= tg if side > 0 else l + sp <= tg): out = 1; break
        out = out or (1 if ((c - en) if side > 0 else (en - c - sp)) > 0 else -1); win += (out > 0) == (x.R > 0)
    print(s, mode, "days", len(days), "both", tot, "same minute and side", same, "same win or loss", win, "| only one has a trade", none)
