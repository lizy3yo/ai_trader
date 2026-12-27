"""Round 143: one won and one lost real trade for each pullback type, buys and sells, for the page. Run variants.py first. python results/round143/pulltypes.py -> types.json"""
import json, runpy
from pathlib import Path
import pandas as pd
H = Path(__file__).resolve().parent; G = runpy.run_path(str(H.parent / "round142/guide.py")); q = pd.read_pickle(H / "variants.pkl"); out = {}
for d, side in ((1, "buy"), (-1, "sell")):
    _, point, x = G["rules"](d); out[side] = []
    for v in ("cross20", "between", "wick50"):
        for win in (True, False):
            for i in q[(q.d == d) & (q.v == v)].i.to_numpy()[::-1]:                    # newest first
                res = G["play"](int(i), d, "take")
                if not (res[0] > 4.5 if win else -1.1 < res[0] < -.9): continue
                e = G["example"](int(i), d, "take", point, x, res)
                if 30 <= len(e["c"]) <= 90: out[side].append(dict(e, type=v)); break
            else: raise SystemExit(f"no example for {side} {v} {win}")
            print("PICK", side, v, "won" if win else "lost", e["tin"], len(e["c"]), "candles")
(H / "types.json").write_text(json.dumps(out), encoding="utf-8")
