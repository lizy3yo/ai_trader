"""Session study (2026-11-22): plan results/SESSION_PLAN.md.

  python tools/session_study.py      -> results/session_study.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402
from tools.scalp_deep import TICK_MK, ticks   # noqa: E402

EXAM, START = pd.Timestamp("2025-01-01"), pd.Timestamp("2016-01-01")
ORDER = ["Asia 19-03", "London 03-08", "Overlap 08-12", "NY pm 12-17", "Rollover 17-19"]
LINES: list[str] = []


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


def session(hour):
    h = np.asarray(hour)
    return np.select([(h >= 19) | (h < 3), (h >= 3) & (h < 8), (h >= 8) & (h < 12), (h >= 12) & (h < 17)],
                     ORDER[:4], ORDER[4])


def part1_2():
    say("== 1. COSTS BY SESSION (real ticks): spread as % of the median 1-min / 5-min move")
    rows = []
    for m in TICK_MK:
        d, _ = ticks(m)
        d["s"] = session(d.ny.dt.hour)
        sp = d.groupby("s").sp.median()
        B = E.load(m, "m1")
        t = pd.DatetimeIndex(B["t"])
        r1 = pd.Series(B["h"] - B["l"]).groupby(session(t.hour)).median()
        B5 = E.load(m, "m1", "5min")
        t5 = pd.DatetimeIndex(B5["t"])
        r5 = pd.Series(B5["h"] - B5["l"]).groupby(session(t5.hour)).median()
        cells = [f"{s.split()[0]} {100 * sp.get(s, np.nan) / r1.get(s, np.nan):4.0f}% / {100 * sp.get(s, np.nan) / r5.get(s, np.nan):3.0f}%"
                 for s in ORDER]
        say(f"   {m:10s} " + " | ".join(cells))
    say("   (first number = vs the 1-minute move, second = vs the 5-minute move; lower is cheaper)\n")
    say("== 2. RANDOM 1:1 SCALPS BY SESSION (stop = target = 2 ATR, real bar spreads, Aug-Nov 2026):"
        " average R per trade = what costs alone take")
    rng = np.random.default_rng(5)
    for tf, rs in (("M1", None), ("M5", "5min")):
        for m in TICK_MK:
            B = E.load(m, "m1", rs)
            ss = session(pd.DatetimeIndex(B["t"]).hour)
            cells = []
            for s in ORDER[:4]:
                cand = np.flatnonzero((ss == s) & np.isfinite(B["atr"]))
                cand = cand[cand < B["n"] - 60]
                if len(cand) < 100:
                    cells.append(f"{s.split()[0]}    n/a")
                    continue
                R = []
                for i in rng.choice(cand, size=min(1500, len(cand)), replace=False):
                    d = 1 if rng.random() < 0.5 else -1
                    fi, a = i + 1, B["atr"][i]
                    ent = B["o"][fi] + (B["sp"][fi] if d > 0 else 0.0)
                    R.append(E.trade_R(B, fi, min(fi + 60, B["n"] - 1), d, ent, ent - 2 * d * a, ent + 2 * d * a)[0])
                cells.append(f"{s.split()[0]} {np.mean(R):+.3f}")
            say(f"   {tf} {m:10s} " + " | ".join(cells))
    say()


def part3():
    say("== 3. EVERY INTRADAY STRATEGY FROM ROUNDS 21-24 (+ usual-exits set), SPLIT BY ENTRY SESSION (2016+)")
    frames = []
    for r in (21, 22, 23, 24):
        d = pd.read_csv(ROOT / f"results/video_r{r}/trades.csv", usecols=["ny", "R", "R_usual", "rule", "tf", "market"],
                        parse_dates=["ny"])
        d["src"] = f"r{r}"
        frames.append(d)
    u = pd.read_csv(ROOT / "results/video_usual/trades.csv", parse_dates=["ny"])
    u = u.assign(rule="USUAL " + u.rule + " k" + u.k.astype(str) + " rr" + u.rr.astype(str), tf="M15", R_usual=np.nan, src="usual")
    frames.append(u[["ny", "R", "R_usual", "rule", "tf", "market", "src"]])
    T = pd.concat(frames, ignore_index=True)
    T = T[(T.tf != "D1") & (T.ny >= START) & ~T.rule.str.startswith("03")]
    T["sess"] = session(T.ny.dt.hour)
    say(f"   {len(T):,} trades, {T.groupby(['rule', 'tf']).ngroups} rule x chart combinations")
    rows = []
    for col, lab in (("R", "A video exits"), ("R_usual", "B usual exits")):
        X = T[np.isfinite(T[col])]
        for (rule, tf, s), g in X.groupby(["rule", "tf", "sess"]):
            S, Q = g[g.ny < EXAM], g[g.ny >= EXAM]
            if len(S) < 30:
                continue
            r = S[col].to_numpy()
            t = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if r.std(ddof=1) > 0 else np.nan
            mp = S.groupby("market")[col].mean()
            h = S.sort_values("ny")[col].to_numpy()
            ok = (t >= 3 and (mp > 0).mean() > 0.5 and h[:len(h) // 2].mean() > 0 and h[len(h) // 2:].mean() > 0
                  and len(Q) >= 10 and Q[col].mean() > 0)
            rows.append(dict(exits=lab, rule=rule[:58], tf=tf, session=s, trades=len(S), avgR=r.mean(), t=t,
                             mk=f"{int((mp > 0).sum())}/{len(mp)}", exam_n=len(Q),
                             exam_avg=Q[col].mean() if len(Q) else np.nan, PASS=ok))
    P = pd.DataFrame(rows)
    pd.set_option("display.width", 260)
    say("   Per session (all rule x chart cells): share with a positive average, median result, number passing")
    agg = P.groupby("session").agg(cells=("avgR", "size"), positive_pct=("avgR", lambda x: 100 * (x > 0).mean()),
                                   median_avgR=("avgR", "median"), passing=("PASS", "sum")).reindex(ORDER)
    say(agg.round(3).to_string())
    say(f"\n   PASS (t >= 3, most markets, both halves, exam 2025-26 positive): {int(P.PASS.sum())} of {len(P)} cells")
    say("   Top 20 cells by luck score (search 2016-2024):")
    say(P.sort_values("t", ascending=False).head(20).round(3).to_string(index=False))
    P.to_csv(ROOT / "results/session_cells.csv", index=False)
    say()


def part4():
    say("== 4. PROVEN GOLD TREND BOT BY ENTRY SESSION (replay 2013-06+, real costs)")
    from bot.backtest import load_csv_bars, load_econ, run_backtest
    from tools.factory import _base
    from tools.research import apply_params
    from tools.trade_extremes import LEGS
    mk, strat, tf, p, start = LEGS["gold"]
    cfg = apply_params(_base(mk), strat, tf, p)
    bars = load_csv_bars(f"data/{mk.lower()}_{tf.lower()}.csv")
    bars = bars[bars.index >= start]
    tl = pd.DataFrame(run_backtest(cfg, bars, load_econ(mk), verbose=False).trade_log)
    tl["R"] = tl.pnl / tl.risk_amount
    ot = pd.to_datetime(tl.open_time).dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
    tl["sess"] = session(ot.dt.tz_convert("America/New_York").dt.hour)
    g = tl.groupby("sess").R.agg(trades="size", avgR="mean", totalR="sum").reindex(ORDER)
    g["win_pct"] = tl.groupby("sess").R.apply(lambda r: 100 * (r > 0).mean()).reindex(ORDER)
    say(g.round(3).to_string())
    say(f"   all sessions: {len(tl)} trades, avg {tl.R.mean():+.3f}R, total {tl.R.sum():+.1f}R")
    say()


def main():
    part1_2()
    part3()
    part4()
    (ROOT / "results/session_study.txt").write_text("\n".join(LINES), encoding="utf-8")


if __name__ == "__main__":
    main()
