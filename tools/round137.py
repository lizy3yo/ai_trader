"""Round 137: the gold 15m 20/50 (close entry) on cheap GFT $5K accounts. Plan: results/ROUND137_PLAN.md. python tools/round137.py -> results/round137/results.txt"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import round126 as R  # noqa: E402
import round136 as Z  # noqa: E402
E, G0, ND, SIZE = Z.E, R.G0, R.ND, 5000
#        price, targets, day, total, trailing, exam floating, funded floating (hard), funded day, funded total, days, split, cap of the first two, consistency, cycle, fee after passing
RULE = {"2 Step GOAT $22": (22, (.08, .06), .04, .10, 0, None, None, .04, .10, 4, .80, .04, None, 14, 0),
        "2 Step GOAT, 1% floating $14": (14, (.08, .06), .04, .10, 0, .01, .01, .04, .10, 4, .80, .04, None, 14, 0),
        "2 Step Premium 3% $16": (16, (.10, .05), .03, .10, 0, None, None, .03, .10, 7, .85, .06, None, 1, 0),
        "1 Step 3% $48": (48, (.10,), .03, .06, 0, None, None, .03, .06, 4, .80, .06, None, 14, 0),
        "1 Step 2% $34": (34, (.10,), .02, .06, 0, None, None, .02, .06, 4, .80, .06, None, 14, 0),
        "Pay Later $5 + $78": (5, (.03,), 9, .08, 1, None, .02, .03, .06, 5, .80, .06, .30, 14, 78)}
EX, FU, HOR = (25, 37.5, 50, 75, 100), (20, 30, 40), 730
T = {}


def rows():
    """Trades with the hourly open result in R, and today's stop size of 0.01 lot."""
    with Pool(2) as p:
        D = E.gather(p.map(Z.job, [("GOLD", "15m", k, 1) for k in range(2)]))
    t, S = D["GOLD", "15m", 1]
    W = E.U.World("GOLD")
    m, b, now = W.m, W.low("15m"), W.m.c[-1]
    hr, full, scale, out = pd.DatetimeIndex(t.tin).hour, t.chk.copy(), None, {}
    hour = (pd.DatetimeIndex(m.t) + pd.Timedelta(hours=7)).floor("h").to_numpy()
    for e in (12, 10):
        t["chk"] = full & (hr < e)
        d = E.book(t, S["Z", "CLOSE"], 5, True).sort_values("j")
        i, s, j, x, r = d.i.to_numpy(), d.d.to_numpy(), d.j.to_numpy(), d.x5.to_numpy(), d.r5.to_numpy()
        px = m.o[j] + np.where(s > 0, m.sp[j], 0)
        at = b["atr"][i]
        dist = np.maximum(np.where(s > 0, px - (b["L"][i] - at), b["H"][i] + at - px), .5 * at)
        q = dist / px
        scale = scale or np.median(q[pd.DatetimeIndex(d.tin) >= "2025-11-01"]) / np.median(q)
        f, L = q * now * scale, []
        for n in range(len(j)):
            h0, h1 = (int(np.clip(G0.searchsorted(pd.Timestamp(hour[k])), 0, len(G0) - 1)) for k in (j[n], x[n]))
            v = w = np.zeros(h1 - h0)
            if h1 > h0:
                a, z = j[n], x[n]
                k = np.clip(G0.searchsorted(pd.DatetimeIndex(hour[a:z])), h0, h1) - h0
                g = pd.DataFrame({"g": k, "c": (m.c[a:z] - px[n]) * s[n] / dist[n], "x": ((m.l[a:z] - px[n]) if s[n] > 0 else (px[n] - m.h[a:z])) / dist[n]}).groupby("g").agg(c=("c", "last"), x=("x", "min")).reindex(range(h1 - h0))
                v = g.c.ffill().fillna(0).to_numpy()
                w = np.maximum(np.where(g.x.isna(), v, g.x), -1.2)
            L.append((h0, h1, v, w, float(r[n]) - .07 / f[n], f[n]))
        out[e] = L
    return out


def init(t):
    T["t"] = t


def daily(tr, d0, days, usd):
    """Per trading day, as a part of the account: worst fall from 5 pm, lowest equity, closed, worst floating, and the highest / lowest hourly equity for a trailing limit."""
    n = min(days, ND - d0)
    bal, op, lo, fl, by = np.zeros(n * 24 + 1), np.zeros(n * 24), np.zeros(n * 24), np.zeros(n * 24), {}
    for h0, h1, v, w, r, f in tr:
        a, z = h0 - d0 * 24, min(h1 - d0 * 24, n * 24)
        if a < 0:
            continue
        if a >= n * 24:
            break
        k = max(1, int(usd / f)) * f / SIZE                                      # whole 0.01 lots, at least one
        op[a:z] += k * v[:z - a]
        lo[a:z] += k * w[:z - a]
        fl[a:z] += np.minimum(k * w[:z - a], 0)
        if h1 - d0 * 24 < n * 24:
            bal[z] += k * r
            fl[z] += min(k * max(r, -1.0), 0)
            by.setdefault(z // 24, []).append(k * r)
    B = np.cumsum(bal[:-1])
    q, eq = np.arange(n) * 24, B + op
    low = np.minimum(B + lo, eq)
    ref = np.r_[0, np.maximum(B[q[1:] - 1], eq[q[1:] - 1])]
    mn = np.minimum.reduceat(low, q)
    peak = np.maximum.accumulate(np.r_[0, np.maximum(B, eq)])[:-1]
    return dict(fall=ref - mn, mn=mn, cl=np.array([sum(by.get(k, [0])) for k in range(n)]), fl=np.minimum.reduceat(fl, q), by=by, peak=peak, low=low, n=n)


def exam(tr, d0, usd, rule):
    _, targets, dl, ml, trail, flo = rule[:6]
    t = d0
    for target in targets:
        left = HOR - (t - d0)
        if left < 1 or t >= ND - 1:
            return "open", t
        D = daily(tr, t, left, usd)
        bad = (D["fall"] >= dl) | (D["mn"] <= -ml)
        if trail:
            bad = (D["low"] <= np.minimum(D["peak"] - ml, 0) - 1e-12).reshape(-1, 24).any(1)
        if flo:
            bad |= D["fl"] <= -flo
        ok = (np.cumsum(D["cl"]) >= target - 1e-12) & (np.cumsum(D["cl"] >= .005 - 1e-12) >= (1 if trail else 3))
        b, o = (int(np.argmax(z)) if z.any() else 9999 for z in (bad, ok))
        if b <= o and b < 9999:
            return "fail", t + b
        if o == 9999:
            return "open", t + D["n"]
        t += o + 1
    return "pass", t


def funded(tr, d0, usd, rule, days):
    """Dollars paid to the user, payouts, how it ended."""
    trail, flo, dl, ml, need, split, cap, cons, cyc = rule[4], *rule[6:14]
    D = daily(tr, d0, days, usd)
    paid, taken, acct, last, n, hits, good, inside, wins, top, peak = 0.0, 0.0, 0.0, 0, 0, 0, 0, False, [], 0.0, 0.0
    for d in range(D["n"]):
        if D["fall"][d] >= dl:
            return paid, n, "lost"
        if trail:
            peak = max(peak, D["peak"][d * 24:d * 24 + 24].max() - taken)
        if D["mn"][d] - taken <= (min(peak - ml, 0) if trail else -ml):
            return paid, n, "lost"
        if flo:
            if D["fl"][d] <= -flo:
                return paid, n, "lost"
        else:
            hit = D["fl"][d] <= -.01
            hits += hit and not inside
            inside = hit
            if hits >= 4:
                return paid, n, "lost"
        c = D["cl"][d]
        acct += c
        good += c >= .005 - 1e-12
        top = max(top, c)
        wins += D["by"].get(d, [])
        if d - last >= cyc and good >= need and wins and max(wins) >= -min(wins) and acct * SIZE >= 100 and (not cons or top <= cons * acct):
            a = min(acct, cap) if n < 2 else acct
            paid += a * SIZE * min(split, (1, .6, .4, .2)[hits]) * .97
            taken += acct                                                        # what is over the cap is deducted
            acct, last, n, good, wins, top, peak = 0.0, d, n + 1, 0, [], 0.0, 0.0
    return paid, n, "alive"


def job(a):
    e, d0, name = a
    tr, rule, out = T["t"][e], RULE[name], []
    for u in EX if not rule[5] else FU:
        res, t = exam(tr, d0, u, rule)
        for f in FU:
            p = funded(tr, t, f, rule, HOR - (t - d0)) if res == "pass" and HOR - (t - d0) > 0 and t < ND - 1 else (0.0, 0, "-")
            out.append((e, d0, name, u, f, res, (t - d0) / 30.44, *p))
    return out


if __name__ == "__main__":
    t = rows()
    ST = [s for s in R.START if s + HOR <= ND]
    with Pool(5, init, (t,)) as p:
        w = pd.DataFrame(sum(p.map(job, [(e, s, n) for e in t for s in ST for n in RULE], chunksize=20), []), columns="win s name ex fu res mo paid n end".split())
    w["era"] = np.where(w.s >= 2191, "23-24", "17-22")
    w["fee"] = w.name.map({k: v[0] for k, v in RULE.items()}) + np.where(w.res == "pass", w.name.map({k: v[14] for k, v in RULE.items()}), 0)
    w["net"] = w.paid - w.fee
    L = []
    for e, tr in t.items():
        h = np.array([x[0] for x in tr]) / 24
        win = np.array([x[1] for x in tr if x[4] > 0]) / 24
        L.append(f"=== entries 03-{e} New York: {len(tr)} trades, {len(win)} winners; most winners in any 28 days {max(((win >= a) & (win < a + 28)).sum() for a in win)}; gaps over 30 days without a new trade {(np.diff(h) > 30).sum()}, longest {np.diff(h).max():.0f} days; stop of 0.01 lot middle ${np.median([x[5] for x in tr]):.0f}, biggest ${max(x[5] for x in tr):.0f}")
        for name in RULE:
            g = w[(w.win == e) & (w.name == name)]
            a = g[g.era == "17-22"].groupby(["ex", "fu"]).net.mean()
            for tag, (u, f) in (("best risk on 2017-22", a.idxmax()),):
                L.append(f"{name}: {tag} exam ${u:g}, funded ${f:g}")
                for era in ("17-22", "23-24"):
                    q = g[(g.ex == u) & (g.fu == f) & (g.era == era)]
                    L.append(f"   starts {era} ({len(q)}): passed {100 * (q.res == 'pass').mean():.0f}% in {q.mo[q.res == 'pass'].median():.1f} months, failed {100 * (q.res == 'fail').mean():.0f}%, open {100 * (q.res == 'open').mean():.0f}% | paid in 24 months ${q.paid.mean():.0f} (after the fee ${q.net.mean():.0f}), payouts {q.n.mean():.1f}, never paid {100 * (q.paid == 0).mean():.0f}%, best ${q.paid.max():.0f}, funded lost {100 * (q.end == 'lost').mean():.0f}%")
                for u2 in sorted(g.ex.unique()):
                    q = g[(g.ex == u2) & (g.fu == f)]
                    L.append(f"      exam ${u2:g}: passed {100 * (q.res == 'pass').mean():.0f}%, failed {100 * (q.res == 'fail').mean():.0f}%, {q.mo[q.res == 'pass'].median():.1f} months, paid ${q.paid.mean():.0f}, never paid {100 * (q.paid == 0).mean():.0f}%")
    print("\n".join(L))
    (R.Y.ROOT / "results/round137/results.txt").write_text("\n".join(L), encoding="utf-8")
