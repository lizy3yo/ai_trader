"""Round 114: risk and account size needed to average $20 a trading day with the bots that passed. Plan: results/ROUND114_PLAN.md"""
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/round114"
GOAL, END = 20.0, "2026-11-04"
PER = {"2017-22": ("2017-01-01", "2022-12-31"), "2023-24": ("2023-01-01", "2024-12-31"), "2025-26": ("2025-01-01", END), "2023-26": ("2023-01-01", END)}
ACC = (1650, 3000, 5000, 8000, 10000, 15000)
L = []


def say(s=""):
    print(s)
    L.append(s)


def daily(t, r):
    """R booked on the closing weekday (weekend closes count on Monday)."""
    d = pd.DatetimeIndex(pd.to_datetime(t)).normalize()
    d = d + pd.to_timedelta(np.where(d.dayofweek >= 5, 7 - d.dayofweek, 0), unit="D")
    return pd.Series(np.asarray(r, float), index=d).groupby(level=0).sum()


def dd(x):
    e = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0, e])[1:] - e).max())


def odds(x, risk, acc, sims=4000, seed=114):
    rng = np.random.default_rng(seed)
    s = rng.integers(0, len(x) - 40, (sims, 7))
    p = np.concatenate([x[s[:, [k]] + np.arange(40)] for k in range(7)], axis=1)[:, :260] * risk
    e = np.cumsum(p, axis=1)
    low = e.min(axis=1)
    return (e[:, -1] < 0).mean(), (low <= -0.5 * acc).mean(), (low <= -0.8 * acc).mean(), np.median(e[:, -1])


def main():
    S = {}
    for c in ("config", "config_btc_keltner", "config_eth_keltner", "config_us500_rsi2", "config_jp225_pullback", "config_nq_vbo", "config_spx_vbo"):
        t = pd.read_csv(ROOT / f"data/backtests/{c}.csv")
        S[c] = daily(t.close_time, t.pnl / t.risk_amount)
    t = pd.read_pickle(ROOT / "results/round110/trades.pkl")
    t = t[t.stream == "ADD"]
    S["add"] = daily(t.tout, t.R)
    g = pickle.load(open(ROOT / "results/round90/trades.pkl", "rb"))["bot"]
    say("gold playbook columns: " + ", ".join(map(str, g.columns)))
    tc = next(c for c in ("TX", "tout", "close_time", "exit", "xt", "out") if c in g.columns)
    rc = next(c for c in ("R", "r") if c in g.columns)
    S["playbook"] = daily(g[tc], g[rc])
    A = ["config", "config_btc_keltner", "config_eth_keltner"]
    C = list(S)[:7]
    SETS = {"A crypto + gold trend (3 bots)": A, "B risk-taker set (5 bots)": A + ["add"], "C income system (7 bots)": C, "D all of them (10 bots)": C + ["add", "playbook"]}
    idx = pd.bdate_range("2017-01-01", END)
    for name, ss in SETS.items():
        x = sum(S[s].reindex(idx, fill_value=0.0) for s in ss)
        pace = {p: x[a:b].mean() for p, (a, b) in PER.items()}
        say(f"\n=== {name}")
        say("  $ a trading day at $33 a trade: " + " / ".join(f"{p} ${33 * v:+.2f}" for p, v in pace.items()))
        for base in ("2023-26", "2025-26"):
            risk = GOAL / pace[base]
            y = x["2023-01-01":] * risk
            m = y.resample("ME").sum()
            say(f"  ${GOAL:.0f} a day at the {base} pace needs ${risk:.0f} a trade ({100 * risk / 1650:.1f}% of $1,650): 2023-26 months avg ${m.mean():+.0f}, middle ${m.median():+.0f}, up {100 * (m > 0).mean():.0f}%, "
                f"best ${m.max():+,.0f}, worst ${m.min():+,.0f}, worst drop ${dd(y.to_numpy()):,.0f}; days in profit {100 * (y > 0).mean():.0f}%")
            for a in ACC:
                q = [odds(x[b:].to_numpy(), risk, a) for b in ("2023-01-01", "2025-01-01")]
                say(f"     ${a:6,}: {100 * risk / a:4.1f}% a trade | year odds 2023-26 / 2025-26 pools: end down {100 * q[0][0]:.0f}% / {100 * q[1][0]:.0f}%, lose half {100 * q[0][1]:.0f}% / {100 * q[1][1]:.0f}%, "
                    f"lose 80% {100 * q[0][2]:.0f}% / {100 * q[1][2]:.0f}%{'  SENSIBLE' if max(q[0][1], q[1][1]) <= 0.05 else ''}")
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
