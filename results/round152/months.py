import sys, json; import read as R, numpy as np, pandas as pd
V = {"US100Cash": [("n100", dict(tf="1h", kind="H4", ent="RETEST", stp="ATR", trend="with", hours="all", tg="5R", rr=0)), ("n100wide", dict(tf="15m", kind="ANY", ent="NOW", stp="SWEEP", trend="with", hours="all", tg="BIG", rr=1))],
     "US500Cash": [("s500", dict(tf="15m", kind="DAY", ent="NOW", stp="ATR", trend="with", hours="3-10", tg="BIG", rr=1))],
     "GOLD": [("gold", dict(tf="15m", kind="ANY", ent="NOW", stp="SWEEP", trend="with", hours="3-10", tg="SWING", rr=1)), ("goldall", dict(tf="15m", kind="ANY", ent="NOW", stp="SWEEP", trend="any", hours="all", tg="SWING", rr=1))]}[R.S]
for n, v in V:
    _, k = R.pick(v); q = R.T.iloc[k]; e = (q.t + pd.Timedelta(hours=7)).dt; u = q["u" + v["tg"]]; h = pd.DataFrame(dict(y=e.year, m=e.month, u=u)); a, b = (h.pivot_table(index="y", columns="m", values="u", aggfunc=f).reindex(index=range(2015, 2027), columns=range(1, 13)).fillna(0).to_numpy() for f in ("sum", "count"))
    M = [[int(round(x)) for x in r] + [int(round(r.sum()))] for r in a]; C = [[int(x) for x in r] + [int(r.sum())] for r in b]; z = [(M[i][j], 2015 + i, j + 1) for i in range(12) for j in range(12) if C[i][j]]; Y = [(M[i][12], 2015 + i) for i in range(12) if C[i][12]]
    print(n, len(q), f"wins {100 * (u > 0).mean():.0f}% ${u.sum():,.0f} drop {R.dd(u.to_numpy()):,.0f} middle reward {q['q' + v['tg']].median():.1f}R best {max(z)} worst {min(z)} best yr {max(Y)} worst yr {min(Y)}"); print(json.dumps([M, C], separators=(",", ":")))
