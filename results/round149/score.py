"""Which reading of TJR's rules takes the trades he shows on his own charts? Direction only, no profit. python results/round149/score.py"""
import sys, itertools; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import numpy as np, pandas as pd, round149b as B
D = {s: B.prepare(s) for s in B.PAIR}; hm = lambda x: str(np.datetime64(int(x), "m"))[11:]; k = lambda d: int(np.datetime64(d).astype("datetime64[D]").astype(int))
HIS = [("2026-05-26", "US100Cash", 1), ("2026-05-27", "US100Cash", -1), ("2026-05-28", "US100Cash", 1), ("2026-05-29", "US100Cash", -1), ("2026-05-29", "US500Cash", -1), ("2026-06-01", "US100Cash", 0)]; rows = []
for zone, pre, gap1, k1, gapst, newest in itertools.product((False, True), (480, 570), (True, False), (1, 2), (True, False), (False, True)):
    out, first, any_ = [], 0, 0
    for d, s, side in HIS:
        x = [B.day(D[s], k(d), D[B.PAIR[s]], 630 if side == 0 else 660, True, zone, pre, gap1, k1, gapst, newest, n) for n in range(3)]; x = [y for y in x if y]
        first += (not x) if side == 0 else bool(x) and x[0][1] == side; any_ += (not x) if side == 0 else any(y[1] == side for y in x)
        out.append(" ".join(f"{'B' if y[1] > 0 else 'S'}{hm(D[s]['t'][y[0]])}" for y in x) or "-")
    rows.append((first, any_, zone, pre, gap1, k1, gapst, newest, *out))
T = pd.DataFrame(rows, columns="first any zone pre gap1 k1 gapst newest Tue(B) Wed(S) Thu(B) FriNQ(S) FriES(S) Mon(-)".split()).sort_values(["first", "any"], ascending=False)
T.to_pickle(Path(__file__).parent / "score.pkl"); print(T.head(22).to_string(index=False)); print(T.groupby("first").size().to_dict())
