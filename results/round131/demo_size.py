"""What the team makes at $1,650 with 2% ($33) a trade and XM's real lot steps. python results/round131/demo_size.py -> demo_size.txt"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "results/round131")]
import bot_check as B  # noqa: E402
from bot.backtest import load_econ, load_csv_bars, run_backtest  # noqa: E402,F401
import bot.backtest as K  # noqa: E402


def lots(per, vmin, st, usd=33):
    n = np.floor(usd / per / st + 1e-9) * st
    return np.where(n < vmin, np.where(vmin * per <= 1.5 * usd, vmin, 0), n)


def main():
    rows, keep, old = [], [], K.run_backtest
    def grab(*a, **k):
        r = old(*a, **k); keep.append(r.trade_log); return r
    K.run_backtest = grab
    for s, n in (("GOLD", "Breakout gold"), ("BTCUSD", "Breakout Bitcoin"), ("ETHUSD", "Breakout Ethereum")):
        B.bot(s); t, e = pd.DataFrame(keep[-1]), load_econ(s); per = (t.risk_amount / t.lots).to_numpy()
        rows += [(n, a, r, l * p) for a, r, l, p in zip(pd.to_datetime(t.close_time), t.pnl / t.risk_amount, lots(per, e.volume_min, e.volume_step), per)]
    T, _, sp = pickle.load(open(ROOT / "results/round128/paths.pkl", "rb")); G0 = pd.date_range("2017-01-01", "2026-12-01", freq="h")
    for x in T:
        if x[0] in ("US100 breakout", "US500 breakout", "S&P 500 dip-buyer"):
            q, vmin, st = sp[x[1]]; per = q / x[8]; rows.append((x[0], G0[x[4]], x[7], float(lots(per, vmin, st)) * per))
    d = pd.DataFrame(rows, columns=["n", "t", "R", "risk"]); d["u"] = d.R * d.risk; L = []
    P = (("2017", "2023", 72), ("2023", "2025", 24), ("2025", "2027", 23))
    def say(n, g):
        r = g[g.t >= "2025-06"]; c = np.r_[0, g.sort_values("t").u.cumsum()]; m = g.groupby(g.t.dt.to_period("M")).u.sum().reindex(pd.period_range("2017-01", "2026-11", freq="M"), fill_value=0)
        L.append(f"{n:20} real lots $ a month " + " / ".join(f"{g[(g.t >= a) & (g.t < b)].u.sum() / k:.0f}" for a, b, k in P) + f" | exact $33: " + " / ".join(f"{33 * g[(g.t >= a) & (g.t < b)].R.sum() / k:.0f}" for a, b, k in P)
                 + f" | risk a trade since June 2025 middle ${r.risk.median():.0f}, skipped {100 * (r.risk == 0).mean():.0f}% | worst drop ${(np.maximum.accumulate(c) - c).max():,.0f}, average ${m.mean():.0f}, middle month ${m.median():.0f}, worst ${m.min():.0f}, best ${m.max():.0f}, up {100 * (m > 0).mean():.0f}% | trades a month {len(g) / 119:.1f}")
    for n in d.n.unique():
        say(n, d[d.n == n])
    say("TEAM", d)
    print("\n".join(L)); Path(__file__).with_name("demo_size.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
