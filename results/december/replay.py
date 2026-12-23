"""Replay 30 Nov - 22 Dec 2026 as if no bot was ever offline: the 7 demo bots at 2% and the 10 $20-a-day bots at 3.5%, each through the bots' own backtester. Prices: fetch.py."""
import contextlib, io, sqlite3, sys
from multiprocessing import Pool
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; OUT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from bot.backtest import run_backtest, load_econ
from bot.config import load_config
from bot.tracker import TradeTracker
START, WARMCHK = pd.Timestamp("2026-11-30"), pd.Timestamp("2026-11-09")
A = {"gold_trend": "config", "us500_dip": "config_us500_rsi2", "jp225": "config_jp225_pullback", "btc": "config_btc_keltner", "eth": "config_eth_keltner", "us100": "config_nq_vbo", "us500": "config_spx_vbo"}
B = {k: f"config_day20_{k}" for k in ("gold_trend", "gold_playbook", "btc", "eth", "btc_add", "eth_add", "us100", "us500", "us500_dip", "jp225")}


def one(a):
    st, k, f = a
    with contextlib.redirect_stdout(io.StringIO()):
        cfg = load_config(str(ROOT / f"{f}.yaml"))
    cfg.capital.compound = "bot"
    bars = pd.read_pickle(OUT / f"{cfg.symbol}.pkl")[cfg.strategy.timeframe]
    db = OUT / f"_{st}_{k}.db"; db.unlink(missing_ok=True); db.with_suffix(".csv").unlink(missing_ok=True)
    tr = TradeTracker(str(db), str(db.with_suffix(".csv")))
    r = run_backtest(cfg, bars, load_econ(cfg.symbol), tracker=tr, verbose=False, start_at=START)
    c = sqlite3.connect(db); t = pd.read_sql("select * from trades", c); c.close()
    t["set"], t["bot"] = st, k
    # was the bot already due to be in a trade before 30 Nov? (information only)
    return t


if __name__ == "__main__":
    with Pool(8) as p:
        t = pd.concat(p.map(one, [("2%", k, f) for k, f in A.items()] + [("3.5%", k, f) for k, f in B.items()], chunksize=1))
    for f in OUT.glob("_*"): 
        try: f.unlink()
        except OSError: pass
    t["R"] = t.pnl / t.risk_amount; t.to_pickle(OUT / "trades.pkl"); L = []
    say = lambda s: (print(s), L.append(s))
    for st, names in (("2%", A), ("3.5%", B)):
        g = t[t.set == st]; say(f"=== {'7 demo bots' if st == '2%' else '10 bots ($20-a-day set)'} at {st} of $1,650, 30 Nov - 22 Dec")
        for k in names:
            x = g[g.bot == k]; say(f"  {k:14} {len(x):2d} trades, {(x.pnl > 0).sum()} won, ${x.pnl.sum():+8.2f}, {x.R.sum():+.2f}R" + (f" (of which still open at the end ${x[x.exit_reason == 'eod'].pnl.sum():+.2f})" if (x.exit_reason == 'eod').any() else ""))
        say(f"  TOTAL {len(g)} trades, {(g.pnl > 0).sum()} won, ${g.pnl.sum():+.2f}, {g.R.sum():+.2f}R")
        w = g.groupby(pd.to_datetime(g.close_time).dt.to_period("W-SUN")).pnl.sum(); say("  by week: " + ", ".join(f"{a.start_time:%d %b} ${v:+.0f}" for a, v in w.items()))
    say("=== every trade, 7 demo bots")
    for r in t[t.set == "2%"].sort_values("open_time").itertuples():
        say(f"  {r.open_time[:16]} {r.bot:10} {r.direction:5} {r.lots} at {r.open_price} stop {r.sl} -> {r.close_time[:16]} {r.close_price} {r.exit_reason:6} ${r.pnl:+.2f} ({r.R:+.2f}R)")
    say("=== real demo trades")
    q = pd.concat([pd.read_sql("select symbol,direction,lots,open_time,open_price,sl,close_time,close_price,pnl from trades", sqlite3.connect(f"file:{f.as_posix()}?mode=ro", uri=True)) for b in ("us100", "us500") for f in sorted((ROOT / "data/accounts").glob(f"*/trades_{b}_vbo.db"))])
    for r in q.sort_values("open_time").itertuples():
        say(f"  {r.open_time[:16]} {r.symbol:10} {r.direction:5} {r.lots} at {r.open_price} stop {r.sl:.2f} -> {r.close_time[:16]} {r.close_price} ${r.pnl:+.2f}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")
