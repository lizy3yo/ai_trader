"""Round 143: real trades that fit the strict 20 rule (A20) and fit on one chart, crossover to exit. python results/round143/examples.py"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd, pickle
W = R.U.World("GOLD"); m, b = W.m, W.low("15m"); O, E = m.o[b["cut"]], b["E"]; T = pickle.load(open(H / "trades.pkl", "rb"))["15m"]; q = R.book(T, "A20")
for d in (1, -1):
    f, w = d * E[20], d * E[50]; n = 0
    for _, t in q[(q.d == d) & (q.r > 150)].iloc[::-1].iterrows():
        i = int(t.i); cr = i - int(np.argmax((f <= w)[:i + 1][::-1])) + 1; bx = int(np.searchsorted(b["end"], t.x, "right"))
        if not (8 <= i - cr <= 34 and bx - i <= 45): continue
        a, z = cr - 5, bx + 3; px, at = m.o[t.j] + (m.sp[t.j] if d > 0 else 0), b["atr"][i]; sl = b["L"][i] - at if d > 0 else b["H"][i] + at
        when = pd.Timestamp(t.t).tz_localize("America/New_York").tz_convert("Asia/Manila"); g = i - 1
        lo, hi = sorted((O[g], b["C"][g])); assert lo <= E[20][g] <= hi
        print("buy" if d > 0 else "sell", when, "usd at 33:", round(t.r), "len", z - a, "cross", cr - a, "sig", i - a, "exit", bx - a, "entry %.1f stop %.1f target %.1f" % (px, sl, px + 5 * (px - sl)), "| 20 at pullback %.1f body %.1f-%.1f" % (E[20][g], lo, hi))
        print(json.dumps([[round(float(v[k]), 1) for v in (O, b["H"], b["L"], b["C"], E[20], E[50])] for k in range(a, z)], separators=(",", ":"))); n += 1
        if n == 2: break
