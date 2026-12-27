"""Round 139: a plain hour-by-hour walk of Instant Premium against the fast version, the first payout, and a tighter 1% rule. python results/round139/check.py"""
import random, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round139 as I
X, A = I.X, I.A
PICK = {5: (.006, .0015, .003), 10: (.004, .002, .003), 25: (.004, .0015, .003), 100: (.003, .0015, .003)}


def walk(d0, c, lim=.01):
    """Premium, written again from the rules: every hour, trade by trade. Returns payouts with their day, how it ended."""
    size = A["size"] * 1000; tr = [x for x in A["L"] if x[0] in c and x[1] >= d0 * 24]; out = []
    end = min(d0 + 730, I.ND) * 24; ev = {}
    for x in tr:
        if x[2] < end: ev.setdefault(x[2], []).append(x)
    bal = peak = ref = 0.0; since = []; good = 0; last = d0; live = []; i = 0; day = 0.0; flat = False
    for h in range(d0 * 24, end):
        d = h // 24; shut = sum(x[3] * x[6] for x in ev.get(h, [])); bal += shut; day += shut; since += [x[3] * x[6] for x in ev.get(h, [])]
        while i < len(tr) and tr[i][1] <= h: live.append(tr[i]); i += 1
        live = [x for x in live if x[2] > h]; op = sum(x[3] * x[4][h - x[1]] for x in live); lo = sum(x[3] * x[5][h - x[1]] for x in live)
        eq = bal + op; low = min(eq, bal + lo); flat = flat or not live
        if min(op, lo, 0) + min(shut, 0) <= -lim or ref - low >= .03 or low <= min(peak - .06, 0) + 1e-12: return out, "lost"
        peak = max(peak, bal, eq)
        if h % 24 == 23:
            good += day >= .005 - 1e-7
            if d - last >= 14 and good >= 5 and since and max(since) >= -min(since) and flat and X.WEEKDAY[d] and bal * size >= 100:
                out.append(((d - d0) / 30.44, (min(bal, .06) if len(out) < 2 else bal) * size * .8 * .97))
                eq -= bal; bal = peak = 0.0; since = []; good = 0; last = d
            ref = max(bal, eq); day = 0.0; flat = False
    return out, "alive"


def job(a):
    size, slip = a; X.init(size, slip); L = []
    c = tuple(I.COL.index((k, v)) for k, v in zip("gcb", PICK[size])); S = [s for s in X.R.START if s + 730 <= I.ND]; w = [walk(s, c) for s in S]
    random.seed(1); bad = sum(abs(sum(p for _, p in w[n][0]) - sum(q[0])) > .01 or w[n][1] != q[2] for n in random.sample(range(len(S)), 40) for q in [I.life(S[n], c, "Premium")])
    fee = I.FEE["Premium"][I.SIZES.index(size)]
    for lim in (.01, .008):
        w = w if lim == .01 else [walk(s, c, lim) for s in S]; v = np.array([sum(p for _, p in o) for o, _ in w]) - fee; f = [o[0][0] if o else 99 for o, _ in w]
        L.append(f"Premium ${size}K ${fee}{' WORSE FILLS' if slip else ''}, closed at {100 * lim:g}% open loss: kept average ${v.mean():,.0f}, middle ${np.median(v):,.0f}, worst 10% ${np.percentile(v, 10):,.0f}, lost money {100 * (v < 0).mean():.0f}%, first payout {np.median(f):.1f} months, account lost {100 * np.mean([h == 'lost' for _, h in w]):.0f}%" + (f" | 40 starts against the fast version: different {bad}" if lim == .01 else ""))
    return L


if __name__ == "__main__":
    with Pool(5) as p: r = p.map(job, [(s, sl) for s in PICK for sl in (0.0, .15)], chunksize=1)
    t = "\n".join(sum(r, [])); print(t); Path(__file__).with_suffix(".txt").write_text(t, encoding="utf-8")
