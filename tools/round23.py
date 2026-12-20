"""Round 23: volatility-expansion long (gold, crypto), Friday weekend-squaring fade, London lunch reversal.

Plan (written before any result): results/ROUND23_PLAN.md
    python tools/round23.py   ->  results/round23/results.txt
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import intraday_r6 as R6  # noqa: E402
import round7 as R7  # noqa: E402
import round9 as R9  # noqa: E402
import round14 as R14  # noqa: E402
import round20 as R20  # noqa: E402
import round22 as R22  # noqa: E402

OUT = ROOT / "results/round23"
DOLLARS = 33.0
PER = R14.A_PER
MKTS = ["GOLD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]


# ------------------------------------------------------------------ A. volatility-expansion long
def daily_engine(sym):
    if sym == "GOLD":
        d = R9.load_h1("GOLD")
        ny = d.index.to_numpy()
        key = (d.index + pd.Timedelta(hours=7)).normalize()        # NY 17:00 day
    else:
        d = R20.load_h4(sym)
        ny = d.ny.to_numpy()
        key = pd.DatetimeIndex(d.time).normalize()
    o, h, l, c, sp = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
    g = pd.DataFrame({"key": np.asarray(key), "i": np.arange(len(c)), "h": h, "l": l}).groupby("key")
    D = pd.DataFrame({"first": g.i.min(), "last": g.i.max(), "high": g.h.max(), "low": g.l.min()})
    D["close"] = c[D["last"].to_numpy()]
    lr = np.log(D.close).diff()
    D["rv5"], D["rv60"] = lr.rolling(5).std(), lr.rolling(60).std()
    pc = D.close.shift(1)
    tr = pd.concat([D.high - D.low, (D.high - pc).abs(), (D.low - pc).abs()], axis=1).max(axis=1)
    D["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    D["sig"] = (D.rv5 > 1.3 * D.rv60) & (D.close > D.close.shift(5))
    return dict(sym=sym, o=o, h=h, l=l, c=c, sp=sp, ny=ny, D=D.reset_index(drop=True), info=R7.swap_info(sym))


def one_trade(E, k, mode):
    D, o, l, sp, ny = E["D"], E["o"], E["l"], E["sp"], E["ny"]
    K = len(D)
    first = D["first"].to_numpy()
    if mode == "hold5":
        kx = min(k + 6, K - 1)
    else:
        rv5, rv60 = D.rv5.to_numpy(), D.rv60.to_numpy()
        j = k + 1
        while j < K - 1 and j < k + 20 and not rv5[j] < rv60[j]:
            j += 1
        kx = min(j + 1, K - 1)
    a, b = first[k + 1], first[kx]
    if b <= a:
        return None, kx
    px = o[a] + sp[a]
    dist = 3 * D.atr.iat[k]
    stop = px - dist
    hs = l[a:b] <= stop
    if hs.any():
        i = a + int(np.argmax(hs))
        xp, xi = (stop if i == a else min(stop, o[i])), i
    else:
        xp, xi = o[b], b
    pnl = xp - px + R7.swap_cost(E["sym"], E["info"], 1, ny[a], ny[xi], px)
    return (ny[xi], pnl / dist, E["sym"]), kx


def sim_A(E, mode):
    sig = E["D"].sig.to_numpy()
    rows, k, K = [], 61, len(sig)
    while k < K - 2:
        if not sig[k]:
            k += 1
            continue
        r, kx = one_trade(E, k, mode)
        if r is not None:
            rows.append(r)
        k = kx
    return rows


def random_A(E, mode, n, a, b, rng):
    D = E["D"]
    t_first = E["ny"][D["first"].to_numpy()]
    ok = np.flatnonzero((np.arange(len(D)) >= 61) & (np.arange(len(D)) < len(D) - 2)
                        & (t_first >= np.datetime64(a)) & (t_first < np.datetime64(b)))
    out = []
    for k in rng.choice(ok, size=n, replace=False):
        r, _ = one_trade(E, int(k), mode)
        if r is not None:
            out.append(r[1])
    return np.mean(out) if out else np.nan


def judge_A(L, name, Es, mode):
    rows = [r for E in Es for r in sim_A(E, mode)]
    L.append(f"  {name}")
    ok_all = True
    rng = np.random.default_rng(23)
    for per, (a, b) in PER.items():
        if per == "EXAM" and not ok_all:
            L.append("    EXAM : not shown (failed BUILD / CHECK)")
            break
        r = R22.in_per(rows, a, b)
        R = np.array([x[1] for x in r]) if r else np.array([])
        avg = R.mean() if len(R) else 0.0
        mt = R22.month_t(r, a, b)
        musd, _, dd = R9.monthly([x[0] for x in r], R * DOLLARS, a, b) if r else (0.0, 0, 0)
        extra = ""
        if per == "BUILD":
            draws = []
            for _ in range(200):
                vals = []
                for E in Es:
                    n = sum(1 for x in r if x[2] == E["sym"])
                    if n:
                        vals.append((random_A(E, mode, n, a, b, rng), n))
                draws.append(sum(v * n for v, n in vals) / sum(n for _, n in vals))
            draws = np.array(draws)
            beat = float(np.mean(avg > draws))
            extra = f" | random entries avg {np.nanmean(draws):+.2f}R, rule beats {beat:.0%}"
            ok = len(R) >= 40 and avg >= 0.20 and mt >= 2.0 and beat >= 0.95
        elif per == "CHECK":
            ok = avg > 0
        else:
            ok = avg > 0 and musd > 0
        ok_all = ok_all and ok
        per_mkt = " ".join(f"{E['sym']} {np.mean([x[1] for x in r if x[2] == E['sym']]):+.2f}R"
                           for E in Es if any(x[2] == E["sym"] for x in r))
        L.append(f"    {per:5}: {len(R):3d} trades avg {avg:+.2f}R monthly t {mt:+.2f} ${musd:+6.1f}/mo drop ${dd:5.0f} "
                 f"[{per_mkt}]{extra} -> {'ok' if ok else 'x'}")
    L.append(f"    -> {'PASS' if ok_all else 'fail'}")
    return ok_all


# ------------------------------------------------------------------ B / C. Friday squaring, London lunch
def task_BC(sym):
    M = R6.load_min(sym)
    o = M["o"]
    out = []
    clk = R14.Clock(M["t"], "America/New_York")
    days = pd.DatetimeIndex(np.unique(clk.date))
    fridays = days[days.dayofweek == 4]
    wk, fr, ab = np.full(len(fridays), np.nan), np.full(len(fridays), np.nan), []
    for i, f in enumerate(fridays):
        a0 = clk.at(f - pd.Timedelta(days=4), tol_min=180)
        a = clk.at(f + pd.Timedelta(hours=12))
        b = clk.at(f + pd.Timedelta(hours=16, minutes=50))
        ab.append((a, b))
        if a0 is not None and a is not None and a > a0:
            wk[i] = o[a] - o[a0]
        if a is not None and b is not None and b > a:
            fr[i] = o[b] - o[a]
    for i, f in enumerate(fridays):
        hw, hf = wk[max(0, i - 52):i], fr[max(0, i - 52):i]
        hw, hf = hw[np.isfinite(hw)], hf[np.isfinite(hf)]
        a, b = ab[i]
        if len(hw) < 30 or len(hf) < 30 or not np.isfinite(wk[i]) or a is None or b is None or b <= a:
            continue
        z, sf = wk[i] / hw.std(ddof=1), hf.std(ddof=1)
        for cfg, k in (("B1 k=1.0", 1.0), ("B2 k=0 (every Friday)", 0.0)):
            if abs(z) > k and z != 0 and sf > 0:
                out.append((np.datetime64(f), cfg, R14.trade(M, a, b, -int(np.sign(z)), sf)))
    clkL = R14.Clock(M["t"], "Europe/London")
    dL = pd.DatetimeIndex(np.unique(clkL.date))
    dL = dL[dL.dayofweek < 5]
    mm = R14.window_moves(M, clkL, dL, (8, 0), (12, 0))
    tm = R14.window_moves(M, clkL, dL, (12, 0), (13, 25))
    for i, dd in enumerate(dL):
        hm, ht = mm[max(0, i - 60):i], tm[max(0, i - 60):i]
        hm, ht = hm[np.isfinite(hm)], ht[np.isfinite(ht)]
        if len(hm) < 40 or len(ht) < 40 or not np.isfinite(mm[i]):
            continue
        a = clkL.at(dd + pd.Timedelta(hours=12))
        b = clkL.at(dd + pd.Timedelta(hours=13, minutes=25))
        if a is None or b is None or b <= a:
            continue
        z, st = mm[i] / hm.std(ddof=1), ht.std(ddof=1)
        for cfg, k in (("C1 k=1.0", 1.0), ("C2 k=0 (every day)", 0.0)):
            if abs(z) > k and z != 0 and st > 0:
                out.append((np.datetime64(dd), cfg, R14.trade(M, a, b, -int(np.sign(z)), st)))
    return sym, out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["ROUND 23 - volatility-expansion long, Friday squaring fade, London lunch reversal (plan: results/ROUND23_PLAN.md)",
         f"$ = R x ${DOLLARS:.0f}. XM spread floor and swaps.", ""]
    passes = []
    G = daily_engine("GOLD")
    C = [daily_engine("BTCUSD"), daily_engine("ETHUSD")]
    L.append("A. VOLATILITY-EXPANSION LONG")
    for name, Es, mode in (("A1 gold, hold 5 days", [G], "hold5"), ("A2 gold, exit when rv5 < rv60 (max 20 days)", [G], "vol"),
                           ("A3 BTC + ETH, hold 5 days", C, "hold5")):
        if judge_A(L, name, Es, mode):
            passes.append(name)
    L.append("")
    with Pool(4) as p:
        res = dict(p.map(task_BC, MKTS))
    for title, cfgs in (("B. FRIDAY WEEKEND-SQUARING FADE (Fri 12:00-16:50 NY)", ["B1 k=1.0", "B2 k=0 (every Friday)"]),
                        ("C. LONDON LUNCH REVERSAL (12:00-13:25 London)", ["C1 k=1.0", "C2 k=0 (every day)"])):
        passes += R14.report(L, title, cfgs, res, PER, 4, True, False)
    L.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
