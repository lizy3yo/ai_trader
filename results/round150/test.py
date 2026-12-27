"""Skip rules on TJR: choose on 2015-2022, look at 2023-2026. python results/round150/test.py SYM -> mix_SYM.pkl"""
import itertools, pickle, sys; from pathlib import Path; import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sym = sys.argv[1]; T = pickle.load(open(H / f"base_{sym}.pkl", "rb")); C23, C25, C17 = (int(np.datetime64(x, "m").astype(int)) for x in ("2023-01-01", "2025-01-01", "2017-01-01"))
STAT = {"4h trend": lambda q: q.trend, "20-day side": lambda q: q.ma, "big level": lambda q: q.big, "before 10:00": lambda q: q.mfirst < 600, "before 10:30": lambda q: q.mfirst < 630, "2R room": lambda q: q.room, "cheap half": lambda q: q.half,
        "quiet morning": lambda q: q.quiet, "busy morning": lambda q: ~q.quiet, "not after big day": lambda q: ~q.afterbig, "no Monday": lambda q: q.dow != 0, "no Friday": lambda q: q.dow != 4, "Tue-Thu": lambda q: q.dow.between(1, 3),
        "no news day": lambda q: ~q.news, "only news days": lambda q: q.news, "no news, no eve": lambda q: ~(q.news | q.eve), "no Fed week": lambda q: ~q.fedweek}
DISC = ("none", "1 a day", "done after 1 loss", "done after 2 losses", "done after 1 win", "done after win or 2 losses", "week -3R", "week +3R", "month -6R", "not after a losing day", "3 losses: next week")
def take(t, x, R, day, wk, mo, rule):
    """indexes of the trades taken, one at a time, with one discipline rule; results count once the trade is closed"""
    keep, busy, cd, cw, cm = [], -1, -1, -1, -1; n = nl = nw = row = 0; sw = sm = sd = 0.; pauses = prev = 0; prevloss = False
    for i in range(len(t)):
        if t[i] <= busy: continue
        if day[i] != cd:
            if n: prevloss = sd < 0
            cd, n, nl, nw, sd = day[i], 0, 0, 0, 0.
        if wk[i] != cw: cw, sw, row = wk[i], 0., 0 if row >= 3 else row
        if mo[i] != cm: cm, sm = mo[i], 0.
        if rule == 1 and n or rule == 2 and nl or rule == 3 and nl > 1 or rule == 4 and nw or rule == 5 and (nw or nl > 1) or rule == 6 and sw <= -3 or rule == 7 and sw >= 3 or rule == 8 and sm <= -6 or rule == 10 and row >= 3: continue
        if rule == 9 and prevloss and not n:
            prevloss = False; cd = day[i]; n = -99; continue
        if rule == 9 and n < 0: continue
        r = R[i]; keep.append(i); busy = x[i]; n += 1; sd += r; sw += r; sm += r
        if r < 0: nl += 1; row += 1
        else: nw += 1; row = 0
    return keep
def stat(R, t, a=None, b=None):
    k = slice(np.searchsorted(t, a) if a else 0, np.searchsorted(t, b) if b else None); r = 750 * R[k]; o = np.r_[0, r.cumsum()]; return len(r), r.sum(), (np.maximum.accumulate(o) - o).max()
if __name__ == "__main__":
    rows = []; mixes = [()] + [(a,) for a in STAT] + list(itertools.combinations(STAT, 2))
    for (rd, ex), q in T.groupby(["read", "exit"]):
        q = q.sort_values("t", kind="stable").drop_duplicates("t"); F = {k: f(q).to_numpy(bool) for k, f in STAT.items()}; t, x, R = q.t.to_numpy(), q.x.to_numpy(), q.R.to_numpy(); d = t // 1440; w = (d + 3) // 7; m = pd.DatetimeIndex(t.astype("datetime64[m]").astype("datetime64[ns]")); m = (m.year * 12 + m.month).to_numpy()
        for mix in mixes:
            k = np.logical_and.reduce([F[a] for a in mix]) if mix else np.ones(len(q), bool)
            if k.sum() < 100: continue
            A = [v[k].tolist() for v in (t, x, R, d, w, m)]; tt, RR = t[k], R[k]
            for c, dn in enumerate(DISC):
                g = take(*A, c); a, b = tt[g], RR[g]; n1, p1, d1 = stat(b, a, None, C23); n2, p2, d2 = stat(b, a, C23); _, p3, _ = stat(b, a, C23, C25); _, p0, _ = stat(b, a, None, C17); n, p, dd = stat(b, a); rows.append((sym, rd, ex, mix, dn, n1, p1, d1, n2, p2, d2, p0, p3, p2 - p3, n, p, dd, 100 * (b > 0).mean()))
    O = pd.DataFrame(rows, columns="sym read exit mix disc n1 p1 d1 n2 p2 d2 p1516 p2324 p2526 n total drop win".split()); O.to_pickle(H / f"mix_{sym}.pkl"); print(sym, len(O), "versions", (O.total > 0).sum(), "make money")
