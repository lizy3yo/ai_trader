"""Check the $20-a-day set as built: the ten configs through the bots' own backtester, one shared $1,650 account, real smallest lots at today's prices, 3.5% a trade, compounding."""
import contextlib, io, json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import round110 as G
from bot.backtest import run_backtest, load_csv_bars, load_econ
from bot.config import load_config
KEYS = ["us100", "us500", "gold_playbook", "gold_trend", "btc", "eth", "btc_add", "eth_add", "us500_dip", "jp225"]
F = Path(__file__).with_name("trades.pkl")


SAVED = {"us100": "config_nq_vbo", "us500": "config_spx_vbo"}   # same rules and data; a fresh run gave the same 1,890 / 1,886 trades


def one(k):
    with contextlib.redirect_stdout(io.StringIO()):
        cfg = load_config(str(ROOT / f"config_day20_{k}.yaml"))
    ec = load_econ(cfg.symbol)
    v = ec if isinstance(ec, dict) else vars(ec)
    if k in SAVED:
        t = pd.read_csv(ROOT / f"data/backtests/{SAVED[k]}.csv", parse_dates=["open_time", "close_time"])
        t = t[t.open_time >= "2017-01-01"]
        px, last = t.open_price, float(t.close_price.iloc[-1])
    else:
        cfg.capital.allocated = cfg.capital.hard_max = 1e6; cfg.risk.daily_loss_limit = 1e9; cfg.capital.compound = "bot"
        bars = load_csv_bars(cfg.backtest.data_csv)
        t = pd.DataFrame(run_backtest(cfg, bars, ec, tracker=None, start_at=pd.Timestamp("2017-01-01")).trade_log)
        t["open_time"], t["close_time"] = pd.to_datetime(t.open_time), pd.to_datetime(t.close_time)
        c = bars["close"] if isinstance(bars.index, pd.DatetimeIndex) else bars.set_index(pd.to_datetime(bars["time"]))["close"]
        px, last = c.asof(pd.DatetimeIndex(t.open_time)).to_numpy(), float(c.iloc[-1])
    print(f"{k}: {len(t)} trades", flush=True)
    lot = t.risk_amount / t.lots / px * last                         # $ one lot risks, moved to today's price
    return list(zip([k] * len(t), t.open_time, t.close_time, t.pnl / t.risk_amount, lot, [v["volume_min"]] * len(t), [v["volume_step"]] * len(t)))


def yr(j):
    G.STARTS, G.RISKS = (1650.0,), (2, 3, 3.5, 5)
    return G.year_odds(j)


def main():
    if F.exists() and "fresh" not in sys.argv:
        d = pd.read_pickle(F)
    else:
        with Pool(4) as p:
            d = pd.DataFrame(sum(p.map(one, KEYS, chunksize=1), []), columns=["k", "tin", "tout", "R", "lot", "vmin", "step"])
        d.to_pickle(F)
    z = pd.Timestamp("2017-01-01"); day = lambda x: (pd.Timestamp(x) - z) / pd.Timedelta(days=1)
    d["a"], d["b"] = (d.tin - z) / pd.Timedelta(days=1), (d.tout - z) / pd.Timedelta(days=1)
    d = d.sort_values("a", kind="stable"); L = []
    say = lambda s: (print(s), L.append(s))
    say("Each bot: R a trade 2017-22 / 2023-24 / 2025-26 | $ the smallest lot risks at today's price, median 2025-26 (the bot skips a trade above $87 at 3.5% of $1,650)")
    for k, g in d.groupby("k"):
        c = [g[(g.tin >= a) & (g.tin < b)] for a, b in (("2017", "2023"), ("2023", "2025"), ("2025", "2027"))]
        m = (c[2].lot * c[2].vmin); say(f"  {k:14} " + " / ".join(f"{x.R.mean():+.2f} (n{len(x)})" for x in c) + f" | ${m.median():.0f}, skipped {100 * (m > 86.6).mean():.0f}%, last trade {str(g.tout.max())[:10]}")
    rows = lambda g: list(zip(g.a, g.b, g.R, g.lot, g.vmin, g.step))
    say("Fixed 3.5% = $57.75 a trade, not growing (start each month at $1,650):")
    for a, b in (("2017-01", "2022-12"), ("2023-01", "2024-12"), ("2025-01", "2026-10"), ("2023-01", "2026-10")):
        ms = pd.period_range(a, b, freq="M"); m = []
        for q in ms:
            g = d[(d.tin >= q.start_time) & (d.tin <= q.end_time)]; m.append(G.play(rows(g), 1650.0, 0.035)[0] - 1650)
        m = pd.Series(m); wd = len(pd.bdate_range(ms[0].start_time, ms[-1].end_time))
        e = m.cumsum(); say(f"  {a}..{b}: ${m.sum() / wd:+.2f} a trading day, month avg ${m.mean():+.0f}, middle ${m.median():+.0f}, up {100 * (m > 0).mean():.0f}%, best ${m.max():+,.0f}, worst ${m.min():+,.0f}, worst drop by month ${(e - e.cummax().clip(lower=0)).min():,.0f}")
    say("One year from $1,650, a share of the balance, growing (2,000 random years):")
    J = [(rows(d[(d.a >= day(a)) & (d.a < day(b))]), day(a), day(b), s) for a, b, s in (("2017-01-01", "2023-01-01", 1), ("2023-01-01", "2026-11-04", 2), ("2025-01-01", "2026-11-04", 3))]
    with Pool(3) as p:
        res = p.map(yr, J, chunksize=1)
    for r, nm in zip(res, ("2017-22", "2023-26", "2025-26")):
        for rk, v in r.items():
            say(f"  {nm} {rk[1]}%: middle end ${v[0]:,.0f}, double {100 * v[1]:.0f}%, end down {100 * v[2]:.0f}%, bust {100 * v[3]:.0f}%, middle worst drop {100 * v[4]:.0f}%, trades {v[5]:.0f}")
    for a in ("2023-01-01", "2025-01-01"):
        v = G.play(rows(d[d.a >= day(a)]), 1650.0, 0.035); say(f"  straight replay from {a}: ${v[0]:,.0f}, worst drop {100 * v[1]:.0f}%")
    Path(__file__).with_name("asbuilt.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
