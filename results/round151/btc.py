"""The Bitcoin versions that got through: neighbours and other markets. python results/round151/btc.py"""
from pathlib import Path; import pandas as pd
H = Path(__file__).resolve().parent; L = lambda s: pd.read_pickle(H / f"{s}_ver.pkl")
V = [("SRs_1h", "3-10", 0, 0, 2), ("SRs_1h", "3-10", 0, 1, 2), ("SDb_any", "all", 1, 0, 2), ("SD_15m", "all", 1, 0, 3)]; MK = "BTCUSD ETHUSD GOLD US100Cash US500Cash EURUSD GBPUSD USDJPY AUDUSD USDCAD USDCHF NZDUSD".split(); X = {s: L(s) for s in MK + ["BTCUSD_0.15", "BTCUSD_0.4"]}
def get(s, tf, z, h, e, f, k):
    o = X[s]; g = o[(o.tf == tf) & (o.zone == z) & (o.hours == h) & (o.ema == e) & (o["first"] == f) & (o.tp == k)]
    return None if not len(g) else g.iloc[0]
S = lambda r: "too few" if r is None else f"{r.n:4d} {r.win:3.0f}% {r.total:9,.0f} drop {r['drop']:7,.0f} per {r.per:4.1f} [{r.p1:,.0f} / {r.p2:,.0f} / {r.p3:,.0f}]"
for z, h, e, f, k in V:
    print(f"== {z} hours {h} ema {e} first {f} {k}R, 1h entry"); [print(f"  {s:12s}", S(get(s, "1h", z, h, e, f, k))) for s in MK + ["BTCUSD_0.15", "BTCUSD_0.4"]]
    [print(f"  BTC {tf} {kk}R ", S(get("BTCUSD", tf, z, h, e, f, kk))) for tf in ("15m", "30m", "1h") for kk in (2, 3, 5) if (tf, kk) != ("1h", k)]
print("== BTC, same entry with no zone"); b = X["BTCUSD"]; [print("  ", r.tf, r.hours, r.ema, r.tp, S(r)) for _, r in b[(b.zone == "BASE") & (b.tf == "1h")].iterrows()]
