"""Round 94: gold AMD deep dive - every confluence, plus a guarded search for a gem (plan: results/ROUND94_PLAN.md)

    python tools/round94.py          -> results/round94/results.txt
    python tools/round94.py random   -> random-timing control for survivors (appends to results.txt)
"""
from __future__ import annotations

import itertools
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
import intraday_r6 as R6  # noqa: E402
import round28 as R28  # noqa: E402

OUT = ROOT / "results/round94"
NS = 1_000_000_000
MIN = 60 * NS
SYM = "GOLD"
MODES = {"today": 1.0, "x1.5": 1.5, "gross": 0.0}
SESS = {"LON": (120, 420, 480, 720, 150), "NY": (420, 900, 900, 1080, 300)}   # range, window (minutes since 17:00 NY), min range minutes
ENTRIES = ("E1 reclaim", "E2 MSS", "E3 FVG")
EXITS = ("X1 other side", "X2 2R", "X3 3R", "X4 BE then 3R", "X5 no target")
CONF = ("C1 trend", "C2 discount", "C3 took PDL/PDH", "C4 SMT vs DXY", "C5 tight range", "C6 displacement",
        "C7 fast rejection", "C8 Tue-Thu", "C9 shallow sweep")
EXTRA = ("N news day", "V high volatility")
FEATS = CONF + EXTRA
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
CLOSE, MID = 1380, 420
USD = 33.0
DXW = {"EURUSD": -0.576, "USDJPY": 0.136, "GBPUSD": -0.119, "USDCAD": 0.091, "USDCHF": 0.036}
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ dollar-index stand-in on gold's minutes
def _load_fx(sym):
    M = R6.load_min(sym)
    return sym, np.asarray(M["t"]).astype("datetime64[ns]").astype("int64"), np.asarray(M["c"], float)


def dxy_on(m):
    f = OUT / "dxy.npy"
    if f.exists():
        return np.load(f)
    g = m.t.astype("int64")
    tot = sum(abs(w) for w in DXW.values())
    out, ok = np.zeros(m.n), np.ones(m.n, bool)
    with Pool(5) as p:
        for sym, t, c in p.map(_load_fx, list(DXW)):
            i = np.searchsorted(t, g, "right") - 1
            good = i >= 0
            i = np.clip(i, 0, len(t) - 1)
            good &= (g - t[i]) <= 5 * MIN
            out += DXW[sym] / tot * np.log(c[i])
            ok &= good
    out[~ok] = np.nan
    np.save(f, out)
    return out


# ------------------------------------------------------------------ 5-minute bars
def bars5(m):
    key = m.t.astype("int64") // (5 * MIN)
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    H, Lo, C = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last]
    pc = np.r_[np.nan, C[:-1]]
    tr = np.fmax(H, pc) - np.fmin(Lo, pc)
    atr = pd.Series(tr).rolling(14).mean().shift(1).to_numpy()
    return dict(cut=cut, last=last, H=H, L=Lo, C=C, atr=atr)


# ------------------------------------------------------------------ signals + confluences
def find_trades(m, dxy):
    tns = m.t.astype("int64")
    pos = (((tns // MIN) % 1440) - 1020) % 1440
    B = bars5(m)
    p5all = pos[B["cut"]]
    nD = len(m.cut)
    DC = m.c[m.ends - 1]
    sma = pd.Series(DC).rolling(20).mean().shift(1).to_numpy()
    prevC = np.r_[np.nan, DC[:-1]]
    up, dn = prevC > sma, prevC < sma
    prevH, prevL = np.r_[np.nan, m.DH[:-1]], np.r_[np.nan, m.DL[:-1]]
    tr = np.fmax(m.DH, prevC) - np.fmin(m.DL, prevC)
    atr100 = pd.Series(tr).rolling(100).mean().shift(1).to_numpy()
    wd = (m.D.astype("datetime64[D]").astype("int64") + 3) % 7                      # 0 Monday
    news = set(pd.to_datetime(pd.read_csv(ROOT / "data/news_events.csv")["date"]).dt.date)
    isnews = np.array([pd.Timestamp(x).date() in news for x in m.D])
    ratio = {s: np.full(nD, np.nan) for s in SESS}
    T = []

    def entry_next(i_min, e):
        j = i_min + 1
        return j if (j < e and tns[j] - tns[i_min] <= 5 * MIN and pos[j] < CLOSE) else None

    for k in range(nD):
        a, e = m.cut[k], m.ends[k]
        A = m.atr[k]
        if not (np.isfinite(A) and A > 0):
            continue
        p = pos[a:e]
        b16 = np.flatnonzero(p < CLOSE)
        if len(b16) == 0:
            continue
        j16 = a + b16[-1]
        im = np.flatnonzero(p >= MID)
        mo = m.o[a + im[0]] if len(im) and p[im[0]] <= MID + 5 else np.nan
        b0, b1 = np.searchsorted(B["cut"], a), np.searchsorted(B["cut"], e)
        p5 = p5all[b0:b1]
        for sname, (r0, r1, w0, w1, need) in SESS.items():
            rr = a + np.flatnonzero((p >= r0) & (p < r1))
            if len(rr) < need:
                continue
            rhi, rlo = m.h[rr].max(), m.l[rr].min()
            R = rhi - rlo
            if R <= 0:
                continue
            ratio[sname][k] = R / A
            dr = dxy[rr]
            dr = dr[np.isfinite(dr)]
            dhi, dlo = (dr.max(), dr.min()) if len(dr) >= 0.5 * len(rr) else (np.nan, np.nan)
            wb = b0 + np.flatnonzero((p5 >= w0) & (p5 < w1))
            if len(wb) < 12:
                continue
            H5, L5, C5 = B["H"][wb], B["L"][wb], B["C"][wb]
            n5 = len(wb)
            tl = int(np.argmax(L5 < rlo)) if (L5 < rlo).any() else n5
            th = int(np.argmax(H5 > rhi)) if (H5 > rhi).any() else n5
            ws = B["cut"][wb[0]]

            def rec(entry, d, i, extb, j, px, pxb, ext, trig_g, first):
                stopl = ext - d * 0.05 * A
                dist = max(d * (px - stopl), 0.1 * A)
                dx = dxy[ws:j + 1]
                dx = dx[np.isfinite(dx)]
                smt = (len(dx) > 0 and np.isfinite(dhi)) and (dx.max() <= dhi if d > 0 else dx.min() >= dlo)
                f = [up[k] if d > 0 else dn[k],
                     (px < mo) if d > 0 else (px > mo),
                     (ext < prevL[k]) if d > 0 else (ext > prevH[k]),
                     bool(smt),
                     False,                                                     # C5 filled in after the loop
                     (B["H"][trig_g] - B["L"][trig_g]) >= 1.5 * B["atr"][trig_g],
                     (i - first) <= 6,
                     1 <= wd[k] <= 3,
                     ((rlo - ext) if d > 0 else (ext - rhi)) < 0.25 * R,
                     isnews[k],
                     A > atr100[k]]
                T.append(dict(sess=sname, entry=entry, k=k, j=j, d=d, pxb=pxb, dist=dist, atr=A,
                              tlev=rhi if d > 0 else rlo, j16=j16, ratio=R / A, f=f))

            # ---- E1 reclaim: first 5-minute close back inside the range
            cands = []
            if tl < n5:
                c = np.flatnonzero((np.arange(n5) >= tl) & (np.arange(n5) < th) & (C5 > rlo))
                if len(c):
                    cands.append((int(c[0]), 1))
            if th < n5:
                c = np.flatnonzero((np.arange(n5) >= th) & (np.arange(n5) < tl) & (C5 < rhi))
                if len(c):
                    cands.append((int(c[0]), -1))
            if cands:
                i, d = min(cands)
                first = tl if d > 0 else th
                seg = L5[first:i + 1] if d > 0 else H5[first:i + 1]
                extb = first + (int(np.argmin(seg)) if d > 0 else int(np.argmax(seg)))
                ext = seg.min() if d > 0 else seg.max()
                j = entry_next(B["last"][wb[i]], e)
                if j is not None:
                    pxb = m.o[j]
                    rec("E1 reclaim", d, i, extb, j, pxb + (m.sp[j] if d > 0 else 0.0), pxb, ext, wb[i], first)
            # ---- E2 MSS and E3 FVG
            mss = []
            for d, first, other in ((1, tl, th), (-1, th, tl)):
                if first >= n5:
                    continue
                ext, extb = (np.inf, -1) if d > 0 else (-np.inf, -1)
                for i in range(first, min(other, n5)):
                    if (d > 0 and L5[i] < ext) or (d < 0 and H5[i] > ext):
                        ext, extb = (L5[i] if d > 0 else H5[i]), i
                    g = wb[extb]
                    if g - 6 < 0:
                        continue
                    if d > 0 and C5[i] > B["H"][g - 6:g].max():
                        mss.append((i, d, extb, ext, first))
                        break
                    if d < 0 and C5[i] < B["L"][g - 6:g].min():
                        mss.append((i, d, extb, ext, first))
                        break
            if mss:
                i, d, extb, ext, first = min(mss)
                j = entry_next(B["last"][wb[i]], e)
                if j is not None:
                    pxb = m.o[j]
                    rec("E2 MSS", d, i, extb, j, pxb + (m.sp[j] if d > 0 else 0.0), pxb, ext, wb[i], first)
                # FVG between the sweep extreme and the shift bar
                gi, ge = wb[i], wb[extb]
                lim = None
                for g in range(gi, ge + 1, -1):
                    if g - 2 < ge:
                        break
                    if d > 0 and B["L"][g] > B["H"][g - 2]:
                        lim = 0.5 * (B["L"][g] + B["H"][g - 2])
                        break
                    if d < 0 and B["H"][g] < B["L"][g - 2]:
                        lim = 0.5 * (B["H"][g] + B["L"][g - 2])
                        break
                if lim is not None:
                    s0 = B["last"][gi] + 1
                    s1 = min(e, s0 + 60)
                    if s0 < s1:
                        sl = slice(s0, s1)
                        stopl = ext - d * 0.05 * A
                        fill = (m.l[sl] + m.sp[sl] <= lim) if d > 0 else (m.h[sl] >= lim)
                        kill = (m.l[sl] <= stopl) if d > 0 else (m.h[sl] + m.sp[sl] >= stopl)
                        okp = pos[sl] < CLOSE
                        fill &= okp
                        if fill.any():
                            fi = int(np.argmax(fill))
                            ki = int(np.argmax(kill)) if kill.any() else 10 ** 9
                            if ki >= fi:
                                jf = s0 + fi
                                px = min(lim, m.o[jf] + m.sp[jf]) if d > 0 else max(lim, m.o[jf])
                                pxb = px - (m.sp[jf] if d > 0 else 0.0)
                                rec("E3 FVG", d, i, extb, jf, px, pxb, ext, wb[i], first)
    # C5 tight range vs its own 60-day median, per session
    med = {s: pd.Series(ratio[s]).rolling(60, min_periods=30).median().shift(1).to_numpy() for s in SESS}
    for r in T:
        r["f"][4] = bool(r["ratio"] < med[r["sess"]][r["k"]])
    return T


# ------------------------------------------------------------------ exits
def sim(m, j, d, pxb, dist, jend, xe, mult, tlev=None):
    sp = m.sp * mult
    px = pxb + np.where(d > 0, sp[j], 0.0)
    if xe == "X1 other side":
        tp = np.where(np.isfinite(tlev) & (d * (tlev - px) > 0), tlev, np.nan)
    elif xe == "X2 2R":
        tp = px + d * 2 * dist
    elif xe in ("X3 3R", "X4 BE then 3R"):
        tp = px + d * 3 * dist
    else:
        tp = np.full(len(j), np.nan)
    tp = np.where(np.isfinite(tp), tp, np.where(d > 0, np.inf, -np.inf))
    be = xe == "X4 BE then 3R"
    stop = px - d * dist
    one = px + d * dist
    hold = jend - j
    out = np.zeros(len(j))
    for ch in np.array_split(np.arange(len(j)), max(1, len(j) // 600)):
        if len(ch) == 0:
            continue
        W = int(hold[ch].max()) + 1
        ar = np.arange(W)
        idx = np.minimum(j[ch][:, None] + ar, m.n - 1)
        live = ar[None, :] <= hold[ch][:, None]
        h, lo, o, s = m.h[idx], m.l[idx], m.o[idx], sp[idx]
        dd = d[ch]
        lng = (dd > 0)[:, None]
        adv = np.where(lng, lo <= stop[ch][:, None], h + s >= stop[ch][:, None]) & live
        fav = np.where(lng, h >= tp[ch][:, None], lo + s <= tp[ch][:, None]) & live
        fav[:, 0] = False
        if be:
            f1m = np.where(lng, h >= one[ch][:, None], lo + s <= one[ch][:, None]) & live
            f1m[:, 0] = False
            f1 = np.where(f1m.any(1), f1m.argmax(1), W)
            bem = np.where(lng, lo <= px[ch][:, None], h + s >= px[ch][:, None]) & live & (ar[None, :] > f1[:, None])
            adv = adv | bem
        fa = np.where(adv.any(1), adv.argmax(1), W)
        ff = np.where(fav.any(1), fav.argmax(1), W)
        win = ff < fa
        loss = (fa <= ff) & (fa < W)
        kx = np.where(win, ff, np.where(loss, fa, hold[ch]))
        r = np.arange(len(ch))
        oo, ss = o[r, kx], s[r, kx]
        lvl = np.where(be & (kx > f1), px[ch], stop[ch]) if be else stop[ch]
        xe_ = jend[ch]
        tfill = m.c[xe_] + np.where(dd > 0, 0.0, sp[xe_])
        fill = np.where(win, np.where(dd > 0, np.maximum(tp[ch], oo), np.minimum(tp[ch], oo + ss)),
                        np.where(loss, np.where(dd > 0, np.minimum(lvl, oo), np.maximum(lvl, oo + ss)), tfill))
        x = j[ch] + kx
        nights = m.cum[m.rk[x]] - m.cum[m.rk[j[ch]]]
        sw = nights * np.where(dd > 0, m.lng, m.sht) * px[ch] / m.ref
        out[ch] = ((fill - px[ch]) * dd + sw) / dist[ch]
    return out


def period_key(t):
    pk = np.select([t < np.datetime64(PER["BUILD"][1]), t < np.datetime64(PER["CHECK"][1])], [0, 1], 2)
    return np.where(t < np.datetime64(PER["BUILD"][0]), -1, pk)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    m = R28.Mkt(SYM)
    dxy = dxy_on(m)
    T = find_trades(m, dxy)
    df = pd.DataFrame([{k: v for k, v in r.items() if k != "f"} for r in T])
    F = np.array([r["f"] for r in T], dtype=bool)
    for i, c in enumerate(FEATS):
        df[c] = F[:, i]
    df["score"] = F[:, :9].sum(1)
    df["pk"] = period_key(m.t[df.j.to_numpy()])
    j, d, pxb, dist, j16 = (df[c].to_numpy() for c in ("j", "d", "pxb", "dist", "j16"))
    d = d.astype(int)
    for md, mu in MODES.items():
        for xe in EXITS:
            df[md + "|" + xe] = sim(m, j, d, pxb, dist, j16, xe, mu, df.tlev.to_numpy())
    df.to_pickle(OUT / "trades.pkl")
    return df


# ------------------------------------------------------------------ report helpers
def st(R):
    R = np.asarray(R, float)
    n = len(R)
    if n < 2:
        return dict(n=n, mean=np.nan, t=np.nan, win=np.nan)
    sd = R.std(ddof=1)
    return dict(n=n, mean=R.mean(), t=R.mean() / (sd / np.sqrt(n)) if sd > 0 else np.nan, win=(R > 0).mean())


WEEKDAYS = sum(np.busday_count(a, min(b, "2026-11-26")) for a, b in PER.values())


def literals():
    lits = [(i, True) for i in range(len(FEATS))] + [(i, False) for i in range(len(FEATS))]
    combos = []
    for size in (1, 2, 3):
        for c in itertools.combinations(range(len(lits)), size):
            if len({lits[q][0] for q in c}) == size:
                combos.append(c)
    return lits, combos


def combo_matrix(df, lits, combos):
    Lm = np.column_stack([df[FEATS[i]].to_numpy() == v for i, v in lits])
    M = np.ones((len(df), len(combos)), bool)
    for ci, c in enumerate(combos):
        col = Lm[:, c[0]].copy()
        for q in c[1:]:
            col &= Lm[:, q]
        M[:, ci] = col
    return M.astype(np.float32)


def tstats(M, R, nmin):
    cnt = M.sum(0)
    s1 = R @ M
    s2 = (R * R) @ M
    with np.errstate(invalid="ignore", divide="ignore"):
        mu = s1 / cnt
        var = (s2 - cnt * mu * mu) / (cnt - 1)
        t = mu / np.sqrt(var / cnt)
    t[cnt < nmin] = np.nan
    return t, mu, cnt


def label(c, lits):
    return " & ".join(("" if lits[q][1] else "NOT ") + FEATS[lits[q][0]] for q in c)


def report(df):
    say("Round 94 - gold AMD deep dive: every confluence + a guarded search (plan: results/ROUND94_PLAN.md)")
    say(f"GOLD 2017-2026, today's XM costs, $ at $33 a trade. {len(df)} trades over 2 sessions x 3 entries.")
    say("")
    say("A. Each setup: all trades | score >= 5 -> trades a year, win%, avg R with costs (no costs), $ a trade, $ a weekday")
    for s in SESS:
        for en in ENTRIES:
            for xe in EXITS:
                parts = []
                for lab, sel in (("all", df.score >= 0), ("score>=5", df.score >= 5)):
                    q = df[(df.sess == s) & (df.entry == en) & sel & (df.pk >= 0)]
                    a, g = st(q["today|" + xe]), st(q["gross|" + xe])
                    parts.append(f"{lab:8s} {a['n'] / (WEEKDAYS / 261):5.0f}/yr win {100 * a['win']:4.1f}% {a['mean']:+.3f}R "
                                 f"({g['mean']:+.3f}) ${a['mean'] * USD:+6.2f}, ${a['mean'] * USD * a['n'] / WEEKDAYS:+5.2f}/day")
                say(f"  {s:3s} {en:10s} {xe:14s} | " + " | ".join(parts))
    say("")
    say("B. Average R by confluence score (0-9): BUILD n/avg | CHECK+EXAM n/avg  (exits X1 other side and X5 no target)")
    for s in SESS:
        for en in ENTRIES:
            for xe in ("X1 other side", "X5 no target"):
                q = df[(df.sess == s) & (df.entry == en)]
                cells = []
                for sc in range(10):
                    b = q[(q.score == sc) & (q.pk == 0)]["today|" + xe]
                    c = q[(q.score == sc) & (q.pk >= 1)]["today|" + xe]
                    if len(b) + len(c) == 0:
                        continue
                    cells.append(f"{sc}: {len(b)}/{b.mean() if len(b) else np.nan:+.2f} {len(c)}/{c.mean() if len(c) else np.nan:+.2f}")
                say(f"  {s:3s} {en:10s} {xe:13s} " + " | ".join(cells))
    say("")
    say("C. Each confluence alone (all sessions + entries, exit X1): avg R with it / without it, BUILD | CHECK+EXAM")
    for c in FEATS:
        out = []
        for lab, ps in (("BUILD", [0]), ("CHECK+EXAM", [1, 2])):
            q = df[df.pk.isin(ps)]
            y, n_ = q[q[c]]["today|X1 other side"], q[~q[c]]["today|X1 other side"]
            out.append(f"{lab} yes {len(y):5d} {y.mean():+.3f}R / no {len(n_):5d} {n_.mean():+.3f}R")
        say(f"  {c:18s} " + " | ".join(out))
    say("")
    say("D. Part 1 gate (score thresholds): BUILD n>=100 & >0 & t>=2 -> CHECK >0 -> EXAM >0 -> 1.5x spread >0 in all")
    stage, surv = [0] * 5, []
    for s in SESS:
        for en in ENTRIES:
            for xe in EXITS:
                for k in (0, 4, 5, 6, 7):
                    stage[0] += 1
                    q = df[(df.sess == s) & (df.entry == en) & (df.score >= k)]
                    b = st(q[q.pk == 0]["today|" + xe])
                    if not (b["n"] >= 100 and b["mean"] > 0 and b["t"] >= 2):
                        continue
                    stage[1] += 1
                    c = st(q[q.pk == 1]["today|" + xe])
                    e = st(q[q.pk == 2]["today|" + xe])
                    tag = f"{s} {en} {xe} score>={k}: {b['mean']:+.3f} (n {b['n']}, t {b['t']:.1f}) / {c['mean']:+.3f} / {e['mean']:+.3f}R"
                    if not c["mean"] > 0:
                        say("  build pass, check fail: " + tag)
                        continue
                    stage[2] += 1
                    if not e["mean"] > 0:
                        say("  check pass, exam fail: " + tag)
                        continue
                    stage[3] += 1
                    xs = [st(q[q.pk == p]["x1.5|" + xe])["mean"] for p in (0, 1, 2)]
                    if min(xs) <= 0:
                        say("  exam pass, 1.5x fail: " + tag)
                        continue
                    stage[4] += 1
                    surv.append(dict(kind="score", sess=s, entry=en, exit=xe, k=k, combo=None))
                    say("  ALL COST GATES PASS: " + tag)
    say(f"  tried {stage[0]}, BUILD {stage[1]}, CHECK {stage[2]}, EXAM {stage[3]}, 1.5x spread {stage[4]}")
    say("")
    say("E. Part 2 - search for a gem: every mix of 1-3 yes/no conditions (22 literals) per setup, n>=80 in BUILD")
    lits, combos = literals()
    rng = np.random.default_rng(94)
    allbest, ceil_setup = [], {}
    perm_best = np.full(50, -np.inf)
    for s in SESS:
        for en in ENTRIES:
            q = df[(df.sess == s) & (df.entry == en) & (df.pk == 0)]
            M = combo_matrix(q, lits, combos)
            for xe in EXITS:
                R = q["today|" + xe].to_numpy(np.float32)
                t, mu, cnt = tstats(M, R, 80)
                sb = []
                for z in range(50):
                    tz, _, _ = tstats(M, rng.permutation(R), 80)
                    sb.append(np.nanmax(tz))
                    perm_best[z] = max(perm_best[z], np.nanmax(tz))
                ceil_setup[(s, en, xe)] = np.percentile(sb, 95)
                for ci in np.argsort(-np.nan_to_num(t, nan=-99))[:5]:
                    allbest.append((float(t[ci]), float(mu[ci]), int(cnt[ci]), s, en, xe, combos[ci]))
    gceil = np.percentile(perm_best, 95)
    say(f"  {len(combos)} mixes x 30 setups = {len(combos) * 30} tries. Noise ceiling (95% of the best t on shuffled results):"
        f" per setup {min(ceil_setup.values()):.2f}-{max(ceil_setup.values()):.2f}, over all 30 setups {gceil:.2f}")
    allbest.sort(key=lambda z: -z[0])
    say("  top 10 by BUILD t -> CHECK / EXAM avg R, CHECK+EXAM t, 1.5x spread BUILD/CHECK/EXAM, verdict")
    for tb, mb, nb, s, en, xe, c in allbest[:10]:
        q = df[(df.sess == s) & (df.entry == en)]
        sel = np.ones(len(q), bool)
        for qq in c:
            sel &= q[FEATS[lits[qq][0]]].to_numpy() == lits[qq][1]
        q = q[sel]
        cc, ee = st(q[q.pk == 1]["today|" + xe]), st(q[q.pk == 2]["today|" + xe])
        ce = st(q[q.pk >= 1]["today|" + xe])
        xs = [st(q[q.pk == p]["x1.5|" + xe])["mean"] for p in (0, 1, 2)]
        ok = tb > ceil_setup[(s, en, xe)] and cc["mean"] > 0 and ee["mean"] > 0 and ce["t"] >= 2 and min(xs) > 0
        say(f"  t {tb:4.1f} {mb:+.3f}R n{nb:4d} | {s} {en} {xe} | {label(c, lits)} -> CHECK {cc['mean']:+.3f} (n{cc['n']}) "
            f"EXAM {ee['mean']:+.3f} (n{ee['n']}) t{ce['t']:+.1f} | 1.5x {xs[0]:+.2f}/{xs[1]:+.2f}/{xs[2]:+.2f} | "
            f"{'GEM CANDIDATE' if ok else 'no'} (ceiling {ceil_setup[(s, en, xe)]:.2f})")
        if ok:
            surv.append(dict(kind="mined", sess=s, entry=en, exit=xe, k=None, combo=[(FEATS[lits[qq][0]], lits[qq][1]) for qq in c]))
    say(f"  survivors so far: {len(surv)}")
    pickle.dump(surv, open(OUT / "survivors.pkl", "wb"))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


def main():
    df = build()
    report(df)


# ------------------------------------------------------------------ random timing control
def random_check():
    surv = pickle.load(open(OUT / "survivors.pkl", "rb"))
    df = pd.read_pickle(OUT / "trades.pkl")
    say("")
    say("F. Random timing control (200 draws; same side, stop / target in daily ATR, clock time, holding time, day +-60)")
    if not surv:
        say("  no survivors - nothing to check")
    m = R28.Mkt(SYM) if surv else None
    rng = np.random.default_rng(941)
    for sv in surv:
        q = df[(df.sess == sv["sess"]) & (df.entry == sv["entry"])]
        if sv["kind"] == "score":
            q = q[q.score >= sv["k"]]
        else:
            for f, v in sv["combo"]:
                q = q[q[f] == v]
        xe = sv["exit"]
        txt = []
        for era, ps in (("BUILD", [0]), ("CHECK+EXAM", [1, 2])):
            z = q[q.pk.isin(ps)]
            j, d = z.j.to_numpy(), z.d.to_numpy().astype(int)
            hold = z.j16.to_numpy() - j
            da = z.dist.to_numpy() / z.atr.to_numpy()
            px0 = z.pxb.to_numpy() + np.where(d > 0, m.sp[j], 0.0)
            ta = d * (z.tlev.to_numpy() - px0) / z.atr.to_numpy()
            real = z["today|" + xe].mean()
            draws = []
            for _ in range(200):
                off = rng.integers(1, 61, size=len(j)) * np.where(rng.random(len(j)) < 0.5, 1, -1)
                tt = m.t[j] + off.astype("timedelta64[D]")
                j2 = np.clip(np.searchsorted(m.t, tt), 1, m.n - 1)
                je = np.minimum(j2 + hold, m.n - 1)
                good = np.abs(m.t[j2] - tt) <= np.timedelta64(2, "m")
                good &= (m.t[je] - m.t[j2]) <= (hold + 120).astype("timedelta64[m]")
                a2 = m.atr[m.di[j2]]
                good &= np.isfinite(a2) & (a2 > 0)
                g = np.flatnonzero(good)
                if len(g) < 10:
                    continue
                pxb = m.o[j2[g]]
                px = pxb + np.where(d[g] > 0, m.sp[j2[g]], 0.0)
                tl = np.where(ta[g] > 0, px + d[g] * ta[g] * a2[g], np.nan)
                draws.append(sim(m, j2[g], d[g], pxb, da[g] * a2[g], je[g], xe, 1.0, tl).mean())
            draws = np.array(draws)
            txt.append(f"{era}: real {real:+.3f}R vs random {draws.mean():+.3f}R, beats {100 * np.mean(real > draws):.0f}%")
        say(f"  {sv['kind']} {sv['sess']} {sv['entry']} {xe} {sv['k'] if sv['k'] is not None else sv['combo']} | " + " | ".join(txt))
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write(chr(10) + chr(10).join(L))


# ------------------------------------------------------------------ extra check: the two gold leads on 9 other markets
LEADS = {"L1 NY MSS, took PDL/PDH, no displacement, deep sweep, 2R": ("NY", "E2 MSS", "X2 2R"),
         "L2 NY reclaim on NFP/CPI/FOMC days, other side": ("NY", "E1 reclaim", "X1 other side")}


def lead_mask(q, name):
    if name.startswith("L1"):
        return q["C3 took PDL/PDH"] & ~q["C6 displacement"] & ~q["C9 shallow sweep"]
    return q["N news day"]


def cross_task(sym):
    m = R28.Mkt(sym)
    T = find_trades(m, np.full(m.n, np.nan))
    df = pd.DataFrame([{k: v for k, v in r.items() if k != "f"} for r in T])
    F = np.array([r["f"] for r in T], dtype=bool)
    for i, c in enumerate(FEATS):
        df[c] = F[:, i]
    df["pk"] = period_key(m.t[df.j.to_numpy()])
    out = {}
    for name, (s, en, xe) in LEADS.items():
        q = df[(df.sess == s) & (df.entry == en)]
        q = q[lead_mask(q, name) & (q.pk >= 0)]
        j, d = q.j.to_numpy(), q.d.to_numpy().astype(int)
        res = {md: sim(m, j, d, q.pxb.to_numpy(), q.dist.to_numpy(), q.j16.to_numpy(), xe, mu, q.tlev.to_numpy())
               for md, mu in (("today", 1.0), ("x1.5", 1.5))}
        out[name] = (q.pk.to_numpy(), res)
    return sym, out


def cross_check():
    syms = [s for s in R28.MARKETS if s != SYM]
    with Pool(5) as p:
        parts = p.map(cross_task, syms)
    say("")
    say("G. Extra check: the two gold leads, unchanged, on the 7 FX majors + BTC + ETH (avg R at today's costs)")
    for name in LEADS:
        rows, allR, allx, allpk = [], [], [], []
        for sym, out in parts:
            pk, res = out[name]
            allR.append(res["today"]); allx.append(res["x1.5"]); allpk.append(pk)
            a = st(res["today"])
            rows.append(f"{sym} {a['n']} {a['mean']:+.2f}")
        R, X, pk = np.concatenate(allR), np.concatenate(allx), np.concatenate(allpk)
        a, b, ce, x = st(R), st(R[pk == 0]), st(R[pk >= 1]), st(X)
        ok = a["mean"] > 0 and a["t"] >= 2 and b["mean"] > 0 and ce["mean"] > 0 and x["mean"] > 0
        say(f"  {name}: pooled n {a['n']} {a['mean']:+.3f}R t {a['t']:.1f} | BUILD {b['mean']:+.3f} | CHECK+EXAM "
            f"{ce['mean']:+.3f} | 1.5x {x['mean']:+.3f} | ${a['mean'] * USD:+.2f} a trade -> {'HOLDS' if ok else 'does not hold'}")
        say("     " + " | ".join(rows))
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write(chr(10) + chr(10).join(L))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "random":
        random_check()
    elif len(sys.argv) > 1 and sys.argv[1] == "cross":
        cross_check()
    else:
        main()
