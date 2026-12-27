"""Do the breakout-team bots (config_team_*.yaml, the live bot code) take the trades that round 131 tested?
    python results/round131/bot_check.py -> bot_check.txt.  A = tested trades (night hours in Manila skipped), B = the same rules day and night, C = the bot itself on its own chart data, at today's spread."""
import dataclasses, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import round125 as Y  # noqa: E402
PER = (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2026-11-06", 22.2))
CFG = {"GOLD": "gold", "BTCUSD": "btc", "ETHUSD": "eth"}


def tested(a):
    s, awake = a
    if not awake:
        Y.H.manila = lambda t: np.full(len(t), 12)
    r = Y.trades((s, "ATR2"))[1]
    d = pd.DataFrame(r, columns=["tin", "tout", "s", "R", "q", "dist"])
    d["tin"], d["tout"] = (pd.to_datetime(d[k]) + pd.Timedelta(hours=7) for k in ("tin", "tout"))
    return d[["tin", "tout", "R"]]


def bot(s, name="", **chg):
    from bot.backtest import load_csv_bars, load_econ, run_backtest
    from bot.config import load_config
    c = load_config(ROOT / f"config_team_{name or CFG[s]}.yaml")
    c.capital.allocated = c.capital.hard_max = 1e7                              # big account: no lot rounding, R is exact
    c.risk.daily_loss_limit = 1e9
    c.backtest.use_bar_spread = False                                           # today's XM spread in every year, as in the tests
    e = dataclasses.replace(load_econ(c.symbol), volume_max=1e12)
    for k, v in chg.items():
        setattr(c.session, k, v)
    b = load_csv_bars(str(ROOT / c.backtest.data_csv))
    t = pd.DataFrame(run_backtest(c, b, e, verbose=False, start_at=pd.Timestamp("2017-01-01")).trade_log)
    return pd.DataFrame({"tin": pd.to_datetime(t.open_time), "tout": pd.to_datetime(t.close_time), "R": t.pnl / t.risk_amount})


def job(a):
    k, s = a
    return a, tested((s, True)) if k == "A" else tested((s, False)) if k == "B" else bot(s)


def line(n, d):
    d = d[d.tin < "2026-11-06"].sort_values("tout")
    c = np.r_[0, 33 * d.R.cumsum()]
    p = [33 * d[(d.tin >= x) & (d.tin < y)].R.sum() / k for x, y, k in PER]
    return f"{n:28} {len(d):4} trades | $ a month {p[0]:.0f} / {p[1]:.0f} / {p[2]:.0f}, average {33 * d.R.sum() / 118.2:.0f} | win {100 * (d.R > 0).mean():.0f}% | worst drop ${(np.maximum.accumulate(c) - c).max():,.0f}"


if __name__ == "__main__":
    with Pool(5) as p:
        D = dict(p.map(job, [(k, s) for s in CFG for k in "ABC"], chunksize=1))
    L = []
    for s in CFG:
        for k, n in zip("ABC", ("tested, nights skipped", "tested, day and night", "the bot")):
            L.append(line(f"{s} {n}", D[k, s]))
        for k in "AB":
            x, y = D[k, s].tin.dt.floor("h").to_numpy(), D["C", s].tin.dt.floor("h").to_numpy()
            L.append(f"    bot trades within 4 hours of a {'night-skipping' if k == 'A' else 'day-and-night'} test trade: {100 * np.mean([np.abs(x - v).min() <= np.timedelta64(4, 'h') for v in y]):.0f}%, and the other way {100 * np.mean([np.abs(y - v).min() <= np.timedelta64(4, 'h') for v in x]):.0f}%")
    for k, n in zip("ABC", ("tested, nights skipped", "tested, day and night", "the bot")):
        L.append(line(f"ALL {n}", pd.concat([D[k, s] for s in CFG])))
    pd.to_pickle(D, Path(__file__).with_name("bot_check.pkl"))
    print("\n".join(L)); Path(__file__).with_name("bot_check.txt").write_text("\n".join(L), encoding="utf-8")
