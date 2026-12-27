"""Round 150: rules for when not to trade. Plan: results/ROUND150_PLAN.md
    python tools/round150.py build US100Cash ...  -> results/round150/base_<SYM>.pkl"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round149 as Z  # noqa: E402
import round149b as B  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/round150"


def leave(o, h, l, c, sp, s, entry, risk, rr, r2=None):
    """(R, exit offset); with r2: half at rr, breakeven, rest at r2"""
    lo, hi, op, cl = (l, h, o, c) if s > 0 else (l + sp, h + sp, o + sp, c + sp)
    out = lambda q, px: ((min(px, op[q]) if s > 0 else max(px, op[q])) - entry) * s / risk
    st, t1, n = entry - s * risk, entry + s * rr * risk, len(o) - 1
    a, b = Z.first(lo <= st if s > 0 else hi >= st), Z.first(hi >= t1 if s > 0 else lo <= t1)
    if min(a, b) == 10 ** 9:
        return (cl[-1] - entry) * s / risk, n
    if a <= b:
        return out(a, st), a
    if r2 is None:
        return rr, b
    t2 = entry + s * r2 * risk
    u = b + 1 + Z.first(lo[b + 1:] <= entry if s > 0 else hi[b + 1:] >= entry)
    v = b + Z.first(hi[b:] >= t2 if s > 0 else lo[b:] <= t2)
    rest, x = (r2, v) if v < u and v < 10 ** 9 else (out(u, entry), u) if u < 10 ** 9 else ((cl[-1] - entry) * s / risk, n)
    return .5 * rr + .5 * rest, x


def news():
    d = pd.read_csv(ROOT / "data/news_events.csv")
    d["k"] = pd.to_datetime(d.date).to_numpy().astype("datetime64[D]").astype(int)
    return set(d.k), set(d.k[d.event == "FOMC"])


def daily(W):
    """per day: morning quiet?, was yesterday big?, side of the 20-day average, high / low helper"""
    t, h, l, c = W["t"], W["h"], W["l"], W["c"]
    td = (t + 360) // 1440
    s = np.flatnonzero(np.r_[True, td[1:] != td[:-1]])
    e = np.r_[s[1:], len(t)]
    ok = e - s > 600
    s, e = s[ok], e[ok]
    d = pd.DataFrame(dict(day=td[s], hi=np.maximum.reduceat(h, s), lo=np.minimum.reduceat(l, s), c=c[e - 1]))
    m = [int(np.searchsorted(t, x * 1440 + 570)) for x in d.day]
    d["am"] = [h[a:b].max() - l[a:b].min() if b - a > 200 else np.nan for a, b in zip(s, m)]
    r = d.hi - d.lo
    d["quiet"] = d.am < d.am.rolling(20).median().shift(1)
    d["afterbig"] = (r > 1.5 * r.rolling(14).mean().shift(1)).shift(1, fill_value=False)
    d["ma"] = np.sign(d.c - d.c.rolling(20).mean()).shift(1)
    return d.set_index("day")


def build(sym):
    W = B.prepare(sym)
    P = B.prepare(B.PAIR[sym]) if sym in B.PAIR else None
    t, D, rows = W["t"], daily(W), []
    N, FED = news()
    for name in "ABCDEF":
        kw = B.READ[name][0]
        for d in D.index:
            if (d + 3) % 7 > 4:
                continue
            b = int(np.searchsorted(t, d * 1440 + 960))
            q = D.loc[d]
            for n in range(5):
                x = B.day(W, int(d), P, 660, True, skip=n, **kw)
                if not x:
                    break
                i, s, entry, risk, r1, r2, near, sw = x[:8]
                A = [W[k][i:b] for k in ("o", "h", "l", "c", "sp")]
                if n == 0:
                    a, _, lv = B.draws(W, int(d))
                    swept = [(z, int(t[k])) for z, px, f, k in lv[:6] if k < b and t[k] >= int(d) * 1440 + 480]
                mid = (W["h"][a:i].max() + W["l"][a:i].min()) / 2
                key = dict(read=name, t=int(t[i]), side=s, risk=risk, mfirst=int(t[i]) % 1440, trend=W["tr"][np.searchsorted(W["ht"], t[i], "right") - 1] == s, ma=q.ma == s,
                           big=any(z == s and k < t[i] for z, k in swept), room=r1 >= 2, half=(mid - entry) * s > 0, quiet=bool(q.quiet), afterbig=bool(q.afterbig), dow=int((d + 3) % 7),
                           news=d in N, eve=(d + (3 if (d + 3) % 7 == 4 else 1)) in N, fedweek=any(d - (d + 3) % 7 + u in FED for u in range(5)))
                for ex, a1, a2 in (("draws", r1, r2), ("1.33R", 4 / 3, None), ("2R", 2., None)):
                    R, x1 = leave(*A, s, entry, risk, a1, a2)
                    rows.append(dict(key, exit=ex, R=R, x=int(t[i + x1])))
    T = pd.DataFrame(rows)
    pickle.dump(T, open(OUT / f"base_{sym}.pkl", "wb"))
    print(sym, len(T), T.groupby(["read", "exit"]).R.agg(["size", "mean"]).round(3).T.to_string(), flush=True)


if __name__ == "__main__":
    for s in sys.argv[2:]:
        build(s)
