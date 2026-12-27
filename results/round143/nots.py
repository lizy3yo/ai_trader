"""Round 143: real charts of what is NOT a trade under the whole-body rule. Everything else about each signal is fine. python results/round143/nots.py"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools"))
import round143 as R
import numpy as np, pandas as pd
W = R.U.World("GOLD"); m, b, B4 = W.m, W.low("15m"), W.B4; O, E, k4, n = m.o[b["cut"]], b["E"], b["k4"], np.arange(b["nb"]); t = m.t[np.minimum(b["end"], m.n - 1)]; hr = pd.DatetimeIndex(t).hour.to_numpy(); bk, last = R.bk, R.last
for d in (1, -1):
    f, w, o, c = d * E[20], d * E[50], d * O, d * b["C"]; h, lo = (b["H"], b["L"]) if d > 0 else (-b["L"], -b["H"]); bot, top, up = np.minimum(o, c), np.maximum(o, c), f > w; at = b["atr"]
    x, off, away, part, whole, p20 = last(R.Z.T.S.X.crosses(up) & b["ok"]), last(~up), last(up & (bot > f)), last(bot < w), last(top < w), last(top < f)
    live = b["ok"] & (n < b["nb"] - 5) & (hr >= 3) & (hr < 10) & (d * (B4["C"] - B4["E"][200])[k4] > 0) & (d * (B4["E"][20] - B4["E"][50])[k4] > 0) & (x >= 0) & (off <= x) & bk(c < o) & (c > o) & (c > bk(h)) & (n - x > 8)
    aw = bk(away, 2) >= x; wide = bk(f - w) > .5 * at; on20 = bk((bot <= f) & (top >= f)); big = bk(top - bot) > .25 * at
    S = {"whole20": live & aw & (part <= x) & bk(f - top > .1 * at) & big & wide & (bk(p20, 2) <= bk(away, 2)) & (n - bk(away, 2) <= 4),
         "wick": live & aw & (part <= x) & bk(bot - f > .08 * at) & bk(f - lo > .15 * at) & big & wide & (n - last(bot <= f) > 5),
         "whole50": live & (bk(away, 3) >= x) & (whole > x) & (n - whole >= 1) & (n - whole <= 5) & (n - last(up & (bot > f) & (n < 1e9)) >= 0) & on20,
         "cross50": live & aw & (part > x) & (whole <= x) & (n - part <= 4) & on20}
    for k, s in S.items():
        idx = np.flatnonzero(s); print("##", "buy" if d > 0 else "sell", k, len(idx))
        for i in idx[::-1][:2]:
            a, z = i - 14, i + 4; mark = {"whole50": int(whole[i]), "cross50": int(part[i])}.get(k, i - 1); when = pd.Timestamp(t[i]).tz_localize("America/New_York").tz_convert("Asia/Manila")
            print(str(when)[:16], "mark", mark - a, "cross", int(x[i]) - a); print(json.dumps([[round(float(v[g]), 1) for v in (O, b["H"], b["L"], b["C"], E[20], E[50])] for g in range(a, z)], separators=(",", ":")))
