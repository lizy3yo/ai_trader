"""Round 97: social-media strategies - Stacey Burke First Red / Green Day and the ADR exhaustion fade.

Plan (written before any result): results/ROUND97_PLAN.md
    python tools/round97.py          -> results/round97/results.txt (+ trades.pkl)
    python tools/round97.py random   -> random-timing control for gate survivors (appends to results.txt)
Today's XM costs (round 27 "today"); live bots untouched.
"""
from __future__ import annotations

import os
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import round28 as R28  # noqa: E402
import round93 as R93  # noqa: E402

OUT = ROOT / "results/round97"
OUT.mkdir(parents=True, exist_ok=True)
DOL = 33.0
NS_MIN = 60 * 10 ** 9
FX = R28.FX
GROUPS = {"GOLD": ["GOLD"], "FX": FX, "CRYPTO": ["BTCUSD", "ETHUSD"]}
MARKETS = ["GOLD"] + FX + ["BTCUSD", "ETHUSD"]
WIN = {"LON": (540, 720), "NY": (900, 1080)}          # minutes since 17:00 New York (02:00-04:59, 08:00-10:59)
PER = {"BUILD": (2017, 2022), "CHECK": (2023, 2024), "EXAM": (2025, 2026)}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def pos_of(m):
    return ((((m.t.astype("int64") // NS_MIN) % 1440) - 1020) % 1440).astype(np.int64)


def bars(m, mins):
    key = m.t.astype("int64") // (mins * NS_MIN)
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    H, Lo, C = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last]
    return cut, last, H, Lo, C


def time_end(m, j, minutes, day_end):
    """Last minute index before t[j] + minutes, capped at day_end."""
    k = np.searchsorted(m.t, m.t[j] + np.timedelta64(minutes, "m"), "left") - 1
    return int(min(max(k, j), day_end))


# ------------------------------------------------------------------ A. First Red Day / First Green Day
def frd_signals(m, pos):
    K = len(m.cut)
    DO = m.o[m.cut]
    DC = m.c[m.ends - 1]
    rng = m.DH - m.DL
    wk = (m.D.astype("int64") + 3) // 7                     # Monday-start week number
    wh = pd.Series(m.DH).groupby(wk).max()
    wl = pd.Series(m.DL).groupby(wk).min()
    pwh = wh.reindex(wk - 1).to_numpy()
    pwl = wl.reindex(wk - 1).to_numpy()
    cut5, last5, H5, L5, C5 = bars(m, 5)
    e20 = pd.Series(C5).ewm(span=20, adjust=False).mean().to_numpy()
    b_of = np.searchsorted(cut5, np.arange(m.n), "right") - 1   # 5-minute bar of each minute
    out = []
    for k in range(2, K):
        a = m.atr[k]
        if not np.isfinite(a) or a <= 0:
            continue
        d1, d2 = k - 2, k - 1
        red = DC[d1] > pwh[d1] and DC[d2] < DO[d2] and rng[d2] < rng[d1]
        grn = DC[d1] < pwl[d1] and DC[d2] > DO[d2] and rng[d2] < rng[d1]
        if not (red or grn):
            continue
        d = -1 if red else 1
        i0, i1 = m.cut[k], m.ends[k]
        p = pos[i0:i1]
        close16 = i0 + int(np.searchsorted(p, 1380, "left")) - 1
        for w, (s0, s1) in WIN.items():
            pre = np.flatnonzero(p < s0)
            inw = np.flatnonzero((p >= s0) & (p < s1))
            if len(pre) == 0 or len(inw) < 60:
                continue
            w0, w1 = i0 + inw[0], i0 + inw[-1]
            ref = m.h[i0:i0 + pre[-1] + 1].max() if d < 0 else m.l[i0:i0 + pre[-1] + 1].min()
            b_a, b_z = b_of[w0], b_of[w1]
            if cut5[b_a] < w0:
                b_a += 1
            took, j = False, -1
            for b in range(b_a, b_z + 1):
                if last5[b] > w1:
                    break
                if not took:
                    took = H5[b] > ref if d < 0 else L5[b] < ref
                if took and ((C5[b] < e20[b]) if d < 0 else (C5[b] > e20[b])):
                    j = last5[b] + 1
                    break
            if j < 0 or j >= close16:
                continue
            ext = m.h[w0:j].max() if d < 0 else m.l[w0:j].min()
            pxb = m.o[j]
            px = pxb + (m.sp[j] if d > 0 else 0.0)
            dist = max((ext - px) * -d + 0.05 * a, 0.1 * a)
            out.append(dict(fam="A", win=w, k=k, j=j, d=d, pxb=pxb, dist=dist, atr=a, jend=time_end(m, j, 180, close16),
                            rev=float((DC[k] - DC[d2]) * d > 0)))
    return out


# ------------------------------------------------------------------ B. ADR exhaustion fade
def adr_signals(m, pos, kmul):
    adr = pd.Series(m.DH - m.DL).rolling(10).mean().shift(1).to_numpy()
    cut15, last15, H15, L15, C15 = bars(m, 15)
    out = []
    b_first = np.searchsorted(cut15, m.cut, "left")
    for k in range(len(m.cut)):
        a, R = m.atr[k], adr[k]
        if not (np.isfinite(a) and np.isfinite(R) and a > 0 and R > 0):
            continue
        i0, i1 = m.cut[k], m.ends[k]
        p = pos[i0:i1]
        close16 = i0 + int(np.searchsorted(p, 1380, "left")) - 1
        hi, lo, thi, tlo = -np.inf, np.inf, -1, -1
        arm = 0
        lvl = np.nan
        b = b_first[k]
        while b < len(cut15) and cut15[b] < i1:
            if H15[b] > hi:
                hi, thi = H15[b], b
            if L15[b] < lo:
                lo, tlo = L15[b], b
            ps = pos[cut15[b]]
            if 480 <= ps < 1320 and last15[b] + 1 < close16:
                if arm == 0:
                    if hi - lo >= kmul * R:
                        if thi > tlo:
                            arm, lvl = -1, lo + kmul * R
                        elif tlo > thi:
                            arm, lvl = 1, hi - kmul * R
                if arm == -1 and C15[b] < lvl:
                    d = -1
                elif arm == 1 and C15[b] > lvl:
                    d = 1
                else:
                    d = 0
                if d:
                    j = last15[b] + 1
                    pxb = m.o[j]
                    px = pxb + (m.sp[j] if d > 0 else 0.0)
                    ext = hi if d < 0 else lo
                    dist = max((ext - px) * -d + 0.05 * a, 0.1 * a)
                    out.append(dict(fam="B", win=f"k{kmul:g}", k=k, j=j, d=d, pxb=pxb, dist=dist, atr=a, adr=R,
                                    jend=close16, rev=np.nan))
                    break
            elif ps >= 1320:
                break
            b += 1
    return out


def pip_of(sym):
    return 0.01 if sym.endswith("JPY") else 0.0001


def task(sym):
    m = R28.Mkt(sym)
    pos = pos_of(m)
    S = frd_signals(m, pos) + adr_signals(m, pos, 1.0) + adr_signals(m, pos, 1.5)
    rows = []
    if not S:
        return sym, rows
    df = pd.DataFrame(S)
    yr = pd.DatetimeIndex(m.t[df.j.to_numpy()]).year.to_numpy()
    for ex in ("A1", "A2", "A3", "B1", "B2"):
        sub = df[df.fam == ex[0]]
        if ex == "A3" and sym not in FX:
            continue
        if sub.empty:
            continue
        j, d = sub.j.to_numpy(), sub.d.to_numpy()
        pxb = sub.pxb.to_numpy()
        dist = sub.dist.to_numpy().copy()
        if ex == "A3":
            dist = np.full(len(sub), 20 * pip_of(sym))
        res = {}
        for mult in (1.0, 1.5, 0.0):
            px = pxb + np.where(d > 0, m.sp[j] * mult, 0.0)
            if ex == "A1":
                tl = px + d * 2.5 * dist
            elif ex == "A3":
                tl = px + d * 50 * pip_of(sym)
            elif ex == "B1":
                tl = px + d * 0.5 * sub.adr.to_numpy()
            elif ex == "B2":
                tl = px + d * 2.0 * dist
            else:
                tl = np.full(len(sub), np.nan)
            res[mult] = R93.sim(m, j, d, pxb, dist, tl, sub.jend.to_numpy(), mult)
        for q, (_, r) in enumerate(sub.iterrows()):
            rows.append(dict(sym=sym, ex=ex, win=r.win, j=int(r.j), t=m.t[int(r.j)], yr=int(yr[sub.index[q]]),
                             d=int(r.d), R=res[1.0][q], R15=res[1.5][q], R0=res[0.0][q], rev=r.rev,
                             ratio=float(dist[q] / r.atr), tg=(np.nan if ex == "A2" else
                                                                (2.5 if ex == "A1" else 2.0 if ex == "B2" else
                                                                 50 / 20 if ex == "A3" else 0.5 * r.adr / dist[q])),
                             hold=int(r.jend - r.j), pos=int(pos[int(r.j)])))
    return sym, rows


def st(r):
    r = r[np.isfinite(r)]
    if len(r) < 3:
        return len(r), np.nan, np.nan, np.nan
    return len(r), r.mean(), r.mean() / r.std(ddof=1) * np.sqrt(len(r)), (r > 0).mean()


def weeks(p):
    a, b = PER[p]
    end = np.datetime64("2026-11-27") if b == 2026 else np.datetime64(f"{b + 1}-01-01")
    return (end - np.datetime64(f"{a}-01-01")).astype("timedelta64[D]").astype(float) / 7


NAMES = {"A1": "First Red/Green Day, 2.5R, 3 h", "A2": "First Red/Green Day, no target, 3 h",
         "A3": "First Red/Green Day, 20-pip stop / 50-pip target (FX)", "B1": "ADR fade, target 50% ADR",
         "B2": "ADR fade, target 2R"}


def report(T):
    say("ROUND 97 - social-media strategies (GOLD, 7 FX majors, BTC, ETH; today's XM costs; $33 a trade)")
    fr = T[T.ex == "A2"]
    say(f"Day 3 after a First Red / Green Day closes the expected way: {np.nanmean(fr.rev) * 100:.0f}% of "
        f"{len(fr)} day-3 trades (50% = coin flip)")
    survivors = []
    for ex in ("A1", "A2", "A3", "B1", "B2"):
        for w in sorted(T[T.ex == ex].win.unique()):
            for g, syms in GROUPS.items():
                s = T[(T.ex == ex) & (T.win == w) & T.sym.isin(syms)]
                if s.empty:
                    continue
                cells = {}
                for p, (a, b) in PER.items():
                    q = s[(s.yr >= a) & (s.yr <= b)]
                    cells[p] = (st(q.R.to_numpy()), st(q.R15.to_numpy())[1], st(q.R0.to_numpy())[1], len(q))
                bn, bm, bt, bw = cells["BUILD"][0]
                need = 100 if g == "GOLD" else 300
                ok = (bn >= need and bm > 0 and bt >= 2 and cells["CHECK"][0][1] > 0 and cells["EXAM"][0][1] > 0 and
                      all(cells[p][1] > 0 for p in PER))
                if ok:
                    survivors.append((ex, w, g))
                say(f"  {ex} {w:4s} {g:6s} {NAMES[ex]}: " + " | ".join(
                    f"{p} n {c[0][0]} ({c[3] / (weeks(p) / 52.18):.0f}/yr) win {c[0][3] * 100:.0f}% {c[0][1]:+.3f}R "
                    f"(t {c[0][2]:+.1f}) ${c[0][1] * DOL:+.2f}/trade ${np.nansum(s[(s.yr >= PER[p][0]) & (s.yr <= PER[p][1])].R) * DOL / weeks(p):+.1f}/week"
                    for p, c in cells.items()) +
                    f" || no costs {cells['BUILD'][2]:+.3f}/{cells['CHECK'][2]:+.3f}/{cells['EXAM'][2]:+.3f}"
                    f" 1.5x {cells['BUILD'][1]:+.3f}/{cells['CHECK'][1]:+.3f}/{cells['EXAM'][1]:+.3f}"
                    f" -> {'PASS gate' if ok else 'fail'}")
    say(f"Gate: {len(survivors)} of 26 pass BUILD/CHECK/EXAM/1.5x" + (f": {survivors}" if survivors else ""))
    return survivors


def main():
    with Pool(5) as pool:
        out = pool.map(task, MARKETS)
    T = pd.DataFrame([r for _, rows in out for r in rows])
    T.to_pickle(OUT / "trades.pkl")
    surv = report(T)
    pickle.dump(surv, open(OUT / "survivors.pkl", "wb"))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


# ------------------------------------------------------------------ random timing control (survivors only)
def rand_task(args):
    sym, rows = args
    m = R28.Mkt(sym)
    rng = np.random.default_rng(97)
    pos = pos_of(m)
    Dn = len(m.cut)
    res = []
    for r in rows:
        k0 = m.di[r["j"]]
        vals = []
        for _ in range(200):
            k = int(np.clip(k0 + rng.integers(1, 61) * (1 if rng.random() < 0.5 else -1), 0, Dn - 1))
            i0, i1 = m.cut[k], m.ends[k]
            jj = i0 + int(np.searchsorted(pos[i0:i1], r["pos"], "left"))
            a = m.atr[k]
            if jj >= i1 - 1 or not np.isfinite(a):
                vals.append(np.nan)
                continue
            dist = r["ratio"] * a
            px = m.o[jj] + (m.sp[jj] if r["d"] > 0 else 0.0)
            tl = px + r["d"] * r["tg"] * dist if np.isfinite(r["tg"]) else np.nan
            je = int(min(jj + r["hold"], i1 - 1))
            vals.append(R93.sim(m, np.array([jj]), np.array([r["d"]]), np.array([m.o[jj]]), np.array([dist]),
                                np.array([tl]), np.array([je]), 1.0)[0])
        res.append(vals)
    return sym, rows, res


def random_check():
    surv = pickle.load(open(OUT / "survivors.pkl", "rb"))
    T = pd.read_pickle(OUT / "trades.pkl")
    txt = ["", "F. Random timing control (200 draws, random day +-60 days, same clock time / side / stop / target / hold)"]
    if not surv:
        txt.append("   no survivors - nothing to test")
    for ex, w, g in surv:
        s = T[(T.ex == ex) & (T.win == w) & T.sym.isin(GROUPS[g])]
        args = [(sym, s[s.sym == sym].to_dict("records")) for sym in GROUPS[g] if (s.sym == sym).any()]
        with Pool(5) as pool:
            out = pool.map(rand_task, args)
        for era, (a, b) in (("BUILD", (2017, 2022)), ("CHECK+EXAM", (2023, 2026))):
            real, draws = [], []
            for sym, rows, res in out:
                for r, v in zip(rows, res):
                    if a <= r["yr"] <= b:
                        real.append(r["R"])
                        draws.append(v)
            D = np.nanmean(np.array(draws, float), axis=0)
            txt.append(f"   {ex} {w} {g} {era}: real {np.mean(real):+.3f}R vs random {D.mean():+.3f}R, "
                       f"beats {100 * np.mean(np.mean(real) > D):.0f}%")
    print("\n".join(txt))
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write("\n".join(txt) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "random":
        random_check()
    else:
        main()
