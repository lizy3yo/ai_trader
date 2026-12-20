"""Round 19: the two passed daily dip-buyer rules (S&P RSI(2), Japan RSI(3) pullback) replicated unchanged on gold, FX, crypto.

Plan (written before any result): results/ROUND19_PLAN.md
    python tools/round19.py   ->  results/round19/results.txt
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round7 as R7  # noqa: E402
import round14 as R14  # noqa: E402

OUT = ROOT / "results/round19"
MARKETS = ["GOLD", "BTCUSD", "ETHUSD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
LONG_ONLY = {"GOLD", "BTCUSD", "ETHUSD"}
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def load(sym):
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_h1.csv", parse_dates=["time"])
    d = d[d.time >= "2014-01-01"].sort_values("time").drop_duplicates("time").reset_index(drop=True)
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    rec = d.spread.to_numpy(float) * econ["point"]
    ok = (d.time >= d.time.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
    d["sp"] = np.maximum(rec, np.median(rec[ok]) * d.close.to_numpy() / np.median(d.close.to_numpy()[ok]))
    d["ny"] = (d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
               .dt.tz_convert("America/New_York").dt.tz_localize(None))
    d = d.dropna(subset=["ny"]).reset_index(drop=True)
    g = d.groupby(d.time.dt.normalize())
    D = pd.DataFrame({"o": g.open.first(), "h": g.high.max(), "l": g.low.min(), "c": g.close.last()})
    D = D[g.size() >= 4]
    pc = D.c.shift(1)
    tr = pd.concat([D.h - D.l, (D.h - pc).abs(), (D.l - pc).abs()], axis=1).max(axis=1)
    D["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    D["rsi2"], D["rsi3"] = rsi(D.c, 2), rsi(D.c, 3)
    D["sma3"], D["sma5"] = D.c.rolling(3).mean(), D.c.rolling(5).mean()
    D["ema200"] = D.c.ewm(span=200, adjust=False).mean()
    return d, D


def fill_index(H, day):
    """First 1-hour bar at least one hour after the start of the server day `day`."""
    k = int(np.searchsorted(H["t"], np.datetime64(day + pd.Timedelta(hours=1))))
    if k < len(H["t"]) and H["t"][k] - np.datetime64(day) < np.timedelta64(30, "h"):
        return k
    return None


def task(sym):
    d, D = load(sym)
    info = R7.swap_info(sym)
    H = {"t": d.time.to_numpy(), "o": d.open.to_numpy(float), "h": d.high.to_numpy(float), "l": d.low.to_numpy(float),
         "sp": d.sp.to_numpy(float), "ny": d.ny.to_numpy()}
    days = D.index
    rows = []
    for rule in ("D1", "D2"):
        sides = (1,) if sym in LONG_ONLY else (1, -1)
        for side in sides:
            k = 200
            while k < len(days) - 2:
                r = D.iloc[k]
                if rule == "D1":
                    sig = r.rsi2 < 15 if side > 0 else r.rsi2 > 85
                else:
                    sig = (r.rsi3 < 10 and r.c > r.ema200) if side > 0 else (r.rsi3 > 90 and r.c < r.ema200)
                if not sig or not np.isfinite(r.atr):
                    k += 1
                    continue
                e = fill_index(H, days[k + 1])
                if e is None:
                    k += 1
                    continue
                px = H["o"][e] + H["sp"][e] if side > 0 else H["o"][e]
                dist = 3 * r.atr
                stop = px - dist if side > 0 else px + dist
                max_hold = 10 if rule == "D1" else 20
                xp, xi, xk = None, None, None
                for m in range(k + 1, min(len(days) - 1, k + 1 + max_hold)):
                    # stop on 1-hour bars during day m (from the fill on)
                    a = e if m == k + 1 else int(np.searchsorted(H["t"], np.datetime64(days[m])))
                    b = int(np.searchsorted(H["t"], np.datetime64(days[m + 1]) + np.timedelta64(1, "h")))
                    seg = slice(a, b)
                    hit = (H["l"][seg] <= stop) if side > 0 else (H["h"][seg] + H["sp"][seg] >= stop)
                    if hit.any():
                        j = a + int(np.argmax(hit))
                        xp = min(stop, H["o"][j]) if side > 0 else max(stop, H["o"][j] + H["sp"][j])
                        xp = stop if j == e else xp
                        xi, xk = j, m
                        break
                    q = D.iloc[m]
                    if rule == "D1":
                        done = (q.c > q.sma3 or q.rsi2 > 70) if side > 0 else (q.c < q.sma3 or q.rsi2 < 30)
                    else:
                        done = q.c > q.sma5 if side > 0 else q.c < q.sma5
                    if done or m - k >= max_hold:
                        j = fill_index(H, days[m + 1])
                        if j is None:
                            break
                        xp = H["o"][j] if side > 0 else H["o"][j] + H["sp"][j]
                        xi, xk = j, m + 1
                        break
                if xp is None:
                    k += 1
                    continue
                pnl = side * (xp - px) + R7.swap_cost(sym, info, side, H["ny"][e], H["ny"][xi], px)
                rows.append((np.datetime64(days[k + 1]), rule, side, pnl / dist))
                k = xk
    return sym, rows


def single_gate(per, st):
    if st["n"] < 3:
        return False
    if per == "BUILD":
        return st["n"] >= 100 and st["avg"] >= 0.10 and st["t"] >= 2.5 and st["yrs_up"] >= 4
    if per == "CHECK":
        return st["avg"] >= 0.05 and st["t"] >= 1
    return st["avg"] > 0.03 and st["t"] >= 1.5 and st["mo_up"] >= 0.5


def tstats(rows, a, b):
    sel = [r for r in rows if np.datetime64(a) <= r[0] < np.datetime64(b)]
    if len(sel) < 3:
        return {"n": len(sel)}
    R = np.array([r[3] for r in sel])
    s = pd.Series(R, index=pd.DatetimeIndex([r[0] for r in sel]))
    yr = s.groupby(s.index.year).sum()
    mo = s.groupby(s.index.to_period("M")).sum()
    return {"n": len(R), "avg": R.mean(), "t": R.mean() / (R.std(ddof=1) / np.sqrt(len(R))), "yrs_up": int((yr > 0).sum()),
            "yrs": len(yr), "mo_up": (mo > 0).mean()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(5) as pool:
        res = pool.map(task, MARKETS)
    data = {sym: [(d, rule, r) for d, rule, side, r in rows] for sym, rows in res}
    L = ["ROUND 19 - passed daily dip-buyer rules replicated on gold / FX / crypto (plan: results/ROUND19_PLAN.md)",
         "$ = R x $33; R = profit / the 3-ATR disaster-stop distance.", ""]
    passes = R14.report(L, "POOLED 10 MARKETS (D1 = S&P RSI(2) dip-buyer, D2 = Japan RSI(3) pullback)", ["D1", "D2"], data, PER,
                        4, True, False)
    L.append("SINGLE-MARKET GATES (BUILD >= 100 trades, avg >= +0.10R, per-trade t >= 2.5, >= 4 of 6 years up)")
    for sym, rows in res:
        for rule in ("D1", "D2"):
            rr = [x for x in rows if x[1] == rule]
            ok_all = True
            parts = []
            for per, (a, b) in PER.items():
                if per == "EXAM" and not ok_all:
                    break
                st = tstats(rr, a, b)
                ok = single_gate(per, st)
                ok_all = ok_all and ok
                parts.append(f"{per} n {st['n']} " + (f"avg {st['avg']:+.2f}R t {st['t']:+.2f} yrs up {st['yrs_up']}/{st['yrs']}"
                                                      if st["n"] >= 3 else "") + f" {'ok' if ok else 'x'}")
            L.append(f"  {sym:7} {rule}: " + " | ".join(parts) + (" -> PASS" if ok_all else ""))
            if ok_all:
                passes.append(f"{sym} {rule}")
    L.append("")
    L.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
