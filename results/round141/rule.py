"""Round 141: the plan's rule. Gold versions with money in every period, 3 in 4 neighbours up in total, and money on another market. python results/round141/rule.py"""
import pickle
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent; L = []; tot = lambda R, k: R[k][:, 1].sum() if k in R else None
good = lambda a: a[:, 0].min() >= 15 and a[:, 0].sum() >= 100 and a[:, 1].min() > 0
O = {s: pickle.load(open(H / f"{s}_5m.pkl", "rb"))[0] for s in ("BTCUSD", "US100Cash", "EURUSD")}
P = (3, 5, 8, 10, 13, 15, 20, 21, 25, 30, 34, 40, 50)
def near(k):
    kind, (a, b), g, e = k; S = list(range(1, 51)) if kind == "CROSS" else list(P); i, j = S.index(a), S.index(b)
    return [(kind, (S[x], S[y]), g, e) for x, y in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= x < y < len(S)]
for t in (1, 2, 3, 4, 5):
    R = pickle.load(open(H / f"GOLD_{t}m.pkl", "rb"))[0]; ok = [k for k in R if (k[3] == "FLIP" or not isinstance(k[3], str)) and good(R[k])]
    nb = [k for k in ok if sum(tot(R, q) > 0 for q in near(k)) >= .75 * len(near(k))]
    s = f"gold {t}m: every period {len(ok)}, neighbours too {len(nb)}"
    if t == 5:
        f = [(k, [m for m in O if tot(O[m], k) > 0]) for k in nb]; f = [(k, m) for k, m in f if m]
        s += f", another market too {len(f)} {dict(Counter(x for _, m in f for x in m))}, kinds {dict(Counter((k[0], k[2], k[3]) for k, _ in f))}, on two markets {sum(len(m) > 1 for _, m in f)}; pullbacks: {[(k[1], k[3], m) for k, m in f if k[0] == 'PULL']}"
    L.append(s)
print("\n".join(L)); (H / "rule.txt").write_text("\n".join(L), encoding="utf-8")
