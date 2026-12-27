"""Proven rules traded by a person in Manila: no action between midnight and 6am. Gold: signals at night are skipped. Crypto: a night close is acted on at the next 4h close.
Minute data on the New York clock; server clock = New York + 7h. $33 a trade."""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import round119 as U, round115 as F
R = U.R


def manila(t):
    return pd.DatetimeIndex(t).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("Asia/Manila").hour.to_numpy()


def bars(m, h):
    s = pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7)
    b = s.floor(f"{h}h"); cut = np.flatnonzero(np.r_[True, b[1:] != b[:-1]]); end = np.r_[cut[1:], m.n]
    H, L, C = np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[end - 1]
    pc = np.r_[C[0], C[:-1]]; tr = np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))
    return cut, end, H, L, C, tr, b[cut]


def ew(x, **k): return pd.Series(x).ewm(adjust=False, **k).mean().to_numpy()


def crypto(m, awake, k=2.0, n=24):
    cut, end, H, L, C, tr, b = bars(m, 4); A = ew(tr, alpha=1 / n); M = ew(C, span=n); up = M + k * A
    act = np.ones(len(cut), bool)
    if awake: act = manila(m.t[np.minimum(end, m.n - 1)]) >= 6
    rows, i = [], 300
    while i < len(cut) - 2:
        if C[i] > up[i] and C[i - 1] <= up[i - 1]:
            e = i
            while e < len(cut) - 2 and not act[e]: e += 1
            if C[e] < M[e]: i = e + 1; continue
            j = int(end[e]); px = m.o[j] + m.sp[j]; x = e + 1
            while x < len(cut) - 2 and not (C[x] < M[x] and act[x]): x += 1
            r, z = F.sim(m, j, px, 1, px - 3 * A[i], int(end[x]), 999.0, 1.0, False)
            rows.append((m.t[j], m.t[z], r)); i = max(int(np.searchsorted(end, z, "right")) , e + 1)
        else: i += 1
    return rows


def gold(m, awake, look=360, tp=5):
    cut, end, H, L, C, tr, b = bars(m, 1); A = ew(tr, alpha=1 / 14); hh = pd.Series(H).rolling(look).max().shift(1).to_numpy(); E = ew(C, span=400)
    up = (C > hh) & (C > E); te = np.minimum(end, m.n - 1); hr = (pd.DatetimeIndex(m.t[te]) + pd.Timedelta(hours=7)).hour.to_numpy()
    ok = (hr >= 9) & (hr < 23)
    if awake: ok &= manila(m.t[te]) >= 6
    rows, busy = [], -1
    for i in np.flatnonzero(up & ok):
        j = int(end[i])
        if i < 2000 or j <= busy or j >= m.n - 1: continue
        px = m.o[j] + m.sp[j]; r, z = F.sim(m, j, px, 1, px - 3 * A[i], m.n - 1, tp / 3, 1.0, False)
        rows.append((m.t[j], m.t[z], r)); busy = z + 180
    return rows


def job(a):
    s, awake, p = a; m = R.R28.Mkt(s)
    q = (gold(m, awake, *p) if s == "GOLD" else crypto(m, awake, *p))
    return a, pd.DataFrame(q, columns=["tin", "tout", "R"]).query("tin >= '2017-01-01'")


def stat(n, g, usd=33):
    g = g.sort_values("tout"); u = g.R * usd; c = u.cumsum().to_numpy(); l = (g.R <= 0).astype(int).reset_index(drop=True)
    mo = u.groupby(g.tout.dt.to_period("M")).sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0)
    p = [u[(g.tin >= a) & (g.tin < b)].sum() / k for (a, b), k in zip(R.PER.values(), (72, 24, 23))]
    return (f"{n:34} {len(g) / 119:4.1f} trades a month | win {100 * (g.R > 0).mean():.0f}% | longest losing run {l.groupby((l == 0).cumsum()).sum().max()} | $ a month {p[0]:+.0f} / {p[1]:+.0f} / {p[2]:+.0f} | worst drop ${(c - np.maximum.accumulate(np.r_[0, c])[1:]).min():,.0f} | "
            f"worst month ${mo.min():+,.0f}, best ${mo.max():+,.0f}, middle ${mo.median():+.0f} | months up {100 * (mo > 0).mean():.0f}% | avg win ${u[u > 0].mean():.0f} loss ${u[u <= 0].mean():.0f} | without best 5 ${u.sum() - u.nlargest(5).sum():,.0f} of ${u.sum():,.0f}")


if __name__ == "__main__":
    jobs = [("GOLD", w, ()) for w in (0, 1)] + [(s, w, ()) for s in ("BTCUSD", "ETHUSD") for w in (0, 1)]
    jobs += [("GOLD", 1, p) for p in ((240, 5), (480, 5), (360, 4), (360, 6))] + [(s, 1, p) for s in ("BTCUSD", "ETHUSD") for p in ((1.5, 24), (2.5, 24), (2.0, 18), (2.0, 30))]
    with Pool(6) as p: D = dict(p.map(job, jobs, chunksize=1))
    old = pd.read_pickle(R.ROOT / "results/round114/trades.pkl"); old = old[old.tin >= "2017-01-01"]; out = []
    for s, k in (("GOLD", "gold_trend"), ("BTCUSD", "btc"), ("ETHUSD", "eth")):
        o = old[old.k == k]; g = D[(s, 0, ())]; same = (g.tin + pd.Timedelta(hours=7)).dt.floor("h").isin(o.tin.dt.floor("h")).mean()
        out += [stat(f"{s} bot (as built)", o), stat(f"{s} rebuilt, always awake", g) + f" | {100 * same:.0f}% same entries as the bot", stat(f"{s} by hand (asleep 12-6)", D[(s, 1, ())])]
        out += [stat(f"   neighbour {q[2]}", v) for q, v in D.items() if q[0] == s and q[1] and q[2]]
    out.append(stat("GOLD + ETH by hand", pd.concat([D[("GOLD", 1, ())], D[("ETHUSD", 1, ())]])))
    out.append(stat("GOLD + ETH + BTC by hand", pd.concat([D[(s, 1, ())] for s in ("GOLD", "ETHUSD", "BTCUSD")])))
    g = old[(old.k == "gold_trend") & (old.tin >= "2026-06-01")]; out.append(f"Smallest gold trade (0.01 lot) since June 2026 risks ${g.lot.median() * .01:.0f} (middle), up to ${g.lot.max() * .01:.0f}")
    print("\n".join(out)); Path(__file__).with_name("human.txt").write_text("\n".join(out), encoding="utf-8")
