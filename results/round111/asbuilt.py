"""Round 111: the six built bold bots in the bot's own backtester - match with research, odds and months."""
import contextlib, io, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import round110 as Y, round111 as Z
from bot.backtest import run_backtest, load_csv_bars, load_econ
from bot.config import load_config
from bot.strategies import get_strategy
OLD = [f"risk_{c}" for c in ("btc", "eth", "btc_add", "eth_add", "gold")]
BOLD = [f"bold_{c}_{e}" for c in ("btc", "eth") for e in ("kelt", "brk", "spike")]

def one(n):
    with contextlib.redirect_stdout(io.StringIO()):
        cfg = load_config(f"config_{n}.yaml")
    cfg.capital.allocated = cfg.capital.hard_max = 1e6; cfg.risk.daily_loss_limit = 1e9; cfg.capital.compound = "bot"
    bars = load_csv_bars(cfg.backtest.data_csv); per = Y.econ(cfg.symbol)[0]
    u = [(cfg.symbol, pd.Timestamp(t["open_time"]), pd.Timestamp(t["close_time"]), t["pnl"] / t["risk_amount"], t["risk_amount"] / t["lots"] / per / bars.open[pd.Timestamp(t["open_time"])])
         for t in run_backtest(cfg, bars, load_econ(cfg.symbol), tracker=None, start_at=pd.Timestamp("2017-01-01")).trade_log]
    live = None
    if n.startswith("bold"):
        s = get_strategy("lt_bold"); f = s.add_indicators(bars, cfg.strategy); need = s.warmup(cfg.strategy) + 50
        ix = np.r_[np.flatnonzero(f.lt_sig.to_numpy()[1000:]) + 1000, np.arange(1000, len(bars), 97)]
        w = [s.add_indicators(bars.iloc[i - need + 1:i + 1], cfg.strategy).iloc[-1] for i in ix]
        live = sum(int(x.lt_sig == f.lt_sig.iat[i] and abs(x.atr / f.atr.iat[i] - 1) < 0.001) for x, i in zip(w, ix)), len(ix)
    return n, u, live, bars.close.iloc[-1]

def main():
    out = []
    with Pool(6) as p:
        got = {n: (u, l, c) for n, u, l, c in p.map(one, OLD + BOLD, chunksize=1)}
    res = {(s, *k): v for s, _, r in pd.read_pickle(ROOT / "results/round111/trades.pkl") for k, v in r.items()}
    last = {u[0][0]: c for u, _, c in got.values()}
    for n in BOLD:
        u, l, _ = got[n]; e = n.split("_")[2].upper()
        r = [x for x in res[(u[0][0], "4h", e, 1, "RE")]["u"] if pd.Timestamp("2017-01-01") <= x[0] <= pd.Timestamp("2026-11-07")]
        a = np.sort(np.array([x[1] for x in u], "datetime64[ns]")); b = np.sort(np.array([x[0] + pd.Timedelta(hours=7) for x in r], "datetime64[ns]"))
        near = lambda x, y: 100 * np.mean([np.abs(y - v).min() <= np.timedelta64(4, "h") for v in x])
        per = [np.mean([x[3] for x in u if str(Y.R.per_of(x[1])) == q]) for q in Y.R.PER]
        out.append(f"  {n:15} {len(u)} trades, avg R a trade " + " / ".join(f"{v:+.2f}" for v in per) + f", wins {100*np.mean([x[3] > 0 for x in u]):.0f}% | research {len(r)} trades, also taken by the bot {near(b, a):.0f}%, "
                   f"bot trades in research {near(a, b):.0f}% | live-size window same signal {l[0]} of {l[1]}")
    E = {s: Y.econ(s) for s in last}
    P = {"OLD": sum((got[n][0] for n in OLD), []), "BOLD": sum((got[n][0] for n in BOLD), [])}
    P["OLD+BOLD"] = P["OLD"] + P["BOLD"]
    day = lambda x: (pd.Timestamp(x) - Z.Z0) / pd.Timedelta(days=1)
    pools = {"2017-22": (0.0, day("2023-01-01")), "2023-26": (day("2023-01-01"), day("2026-11-06"))}
    rows = {k: Z.money_rows(v, E, last) for k, v in P.items()}
    with Pool(6, initializer=Z.init_risks) as p:
        o = dict(zip([(k, q) for k in P for q in pools], p.map(Y.year_odds, [([r for r in rows[k] if a <= r[0] < b], a, b, 1300 + i) for k in P for i, (a, b) in enumerate(pools.values())], chunksize=1)))
    for s in Y.STARTS:
        pick = {}
        for k in P:
            for rk in Z.RISKS:
                q = [o[(k, x)][(s, rk)] for x in pools]; rp = Y.play([r for r in rows[k] if r[0] >= day("2025-01-01")], s, rk / 100)
                if all(v[3] <= .1 for v in q): pick[(k, rk)] = min(v[0] for v in q)
                out.append(f"  ${s:,.0f} {k:8} {rk:2d}% | " + " | ".join(f"{n} ${v[0]:,.0f} x2 {100*v[1]:.0f}% down {100*v[2]:.0f}% bust {100*v[3]:.0f}% drop {100*v[4]:.0f}% n {v[5]:.0f}" for n, v in zip(pools, q)) + f" | 2025-> ${rp[0]:,.0f} (drop {100*rp[1]:.0f}%)")
        b = max(pick, key=pick.get); out.append(f"  ${s:,.0f} best by the rule: {b[0]} at {b[1]}% (${pick[b]:,.0f})")
    for k in P:
        for rk in (1, 2, 5):
            m = Z.monthly(P[k], rk); e = m["2025":]
            run = mx = 0
            for v in m: run = run + 1 if v <= 0 else 0; mx = max(mx, run)
            out.append(f"  month {k:8} {rk}% | up {100*(m>0).mean():.0f}% middle ${1650*m.median():+.0f} best ${1650*m.max():+,.0f} worst ${1650*m.min():+.0f} usual ${1650*m.quantile(.25):+.0f} to ${1650*m.quantile(.75):+.0f} +50% {(m>=.5).sum()} of {len(m)} dry {mx} | 2025-26 up {100*(e>0).mean():.0f}% middle ${1650*e.median():+.0f}")
    txt = "\n".join(out); (ROOT / "results/round111/asbuilt.txt").write_text(txt, encoding="utf-8"); print(txt)

if __name__ == "__main__":
    main()
