import sqlite3, pandas as pd, numpy as np, json
S = {  # name: (db, min account at 2% risk, from results/LOT_CHECK.md / WHAT_WORKS)
 "ETH Keltner (crypto 4h)": ("trades_eth_keltner", 75),
 "Japan 225 pullback (daily)": ("trades_jp225_pullback", 99),
 "S&P 500 dip-buyer (daily)": ("trades_us500_rsi2", 828),
 "BTC Keltner (crypto 4h)": ("trades_btc_keltner", 841),
 "Gold trend breakout (1h)": ("trades", 1617),
}
ev = []
for n, (db, m2) in S.items():
    d = pd.read_sql("select * from trades", sqlite3.connect(f"data/{db}.db"))
    d["R"] = d.pnl / d.risk_amount
    for _, r in d.iterrows():
        ev.append((pd.Timestamp(r.open_time), pd.Timestamp(r.close_time), n, r.R, m2))
ev.sort()

def sim(start, risk, end="2026-11-30", eq0=500.0):
    eq, open_ = eq0, []
    hist, first = [(pd.Timestamp(start), eq)], {}
    for ot, ct, n, R, m2 in [e for e in ev if pd.Timestamp(start) <= e[0] <= pd.Timestamp(end)]:
        # close trades that ended before this open
        for x in sorted([o for o in open_ if o[0] <= ot]):
            eq += x[1]; hist.append((x[0], eq)); open_.remove(x)
        if eq >= m2 * 2 / risk:
            first.setdefault(n, (ot.date().isoformat(), round(eq)))
            open_.append((ct, R * eq * risk / 100))
    for x in sorted(open_):
        eq += x[1]; hist.append((x[0], eq))
    h = pd.Series([v for _, v in hist], index=[t for t, _ in hist]).sort_index()
    h = h[~h.index.duplicated(keep="last")]
    mo = h.resample("ME").last().ffill()
    yrs = (h.index[-1] - h.index[0]).days / 365.25
    cagr = (h.iloc[-1] / eq0) ** (1 / yrs) - 1
    dd = (h / h.cummax() - 1).min()
    mret = mo.pct_change().dropna()
    yr = mo.resample("YE").last()
    yearly = (yr / yr.shift(1).fillna(eq0) - 1)
    return {"final": round(h.iloc[-1]), "cagr": round(100 * cagr, 1), "monthly_median": round(100 * mret.median(), 1),
            "monthly_avg": round(100 * ((1 + cagr) ** (1 / 12) - 1), 1), "worst_dd": round(100 * dd), "months_up": round(100 * (mret > 0).mean()),
            "worst_month": round(100 * mret.min(), 1), "first": first,
            "yearly": {str(k.year): round(100 * v) for k, v in yearly.items()},
            "path": {k.strftime("%Y-%m"): round(v) for k, v in mo.items()}}

out = {}
for start in ("2016-12-29", "2021-01-01"):
    for risk in (1, 2, 3):
        r = sim(start, risk)
        out[f"{start[:4]}_{risk}"] = r
        print(start, f"{risk}%", {k: r[k] for k in ("final", "cagr", "monthly_avg", "monthly_median", "worst_dd", "months_up", "worst_month")})
        print("   first trade:", r["first"])
        print("   yearly:", r["yearly"])
json.dump(out, open("results/plan_sim.json", "w"), indent=1)
