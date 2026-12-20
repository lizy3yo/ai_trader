import sys, numpy as np, pandas as pd
sys.path.insert(0, r"C:\00-SideProject\AI_Trading\tools")
import intraday_r5 as T
_prep = T.prepare
def prep0(sym):
    M, X, s = _prep(sym)
    M["sp"] = np.zeros_like(M["sp"])
    return M, X, s
T.prepare = prep0
def run(sym):
    return T.run_market(sym)
if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(4) as p:
        allres = dict(p.map(run, T.MARKETS))
    keys = sorted({k for r in allres.values() for k in r})
    rows = []
    for k in keys:
        R = np.concatenate([allres[s][k][0] for s in T.MARKETS]); TT = np.concatenate([allres[s][k][1] for s in T.MARKETS])
        o = np.argsort(TT); b = T.period_stats(R[o], TT[o], "build")
        per = {s: T.period_stats(*allres[s][k], "build").get("avg") for s in ("US500Cash", "US100Cash", "GOLD", "EURUSD")}
        rows.append({"family": k[0], "config": k[1], "b_avg_gross": b["avg"], "b_t_gross": b["td"], **{f"{s}": v for s, v in per.items()}})
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(df.round(3).to_string(index=False))
