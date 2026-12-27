import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "tools")); import round140 as Z
D = pickle.load(open(H / "m1.pkl", "rb"))["15m"][0]; old = pickle.load(open(H.parents[1] / "results/round140/GOLD.pkl", "rb"))["15m"][0]
g = lambda t: Z.book(t, t[Z.BASE] & Z.hours(t, "3-10"), "5R").set_index("tin"); a, b = g(old), g(D); b = b[b.index >= "2017"]
c = a[["d", "px", "dist", "r 5R", "t 5R"]].join(b[["px", "dist", "r 5R", "t 5R"]], rsuffix=" new"); c["diff"] = c["r 5R new"] - c["r 5R"]
pd.set_option("display.width", 250); print("sum R", a["r 5R"].sum(), b["r 5R"].sum()); print("price differs", (c.px != c["px new"]).sum(), "stop differs", (~np.isclose(c.dist, c["dist new"])).sum(), "exit time differs", (c["t 5R"] != c["t 5R new"]).sum()); print(c[c["diff"].abs() > .02].to_string()); print(c["diff"].describe())
