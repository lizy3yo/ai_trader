"""Round 20: pyramiding (adding to winners) on the crypto Keltner bots.

Plan (written before any result): results/ROUND20_PLAN.md
    python tools/round20.py   ->  results/round20/results.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round7 as R7  # noqa: E402
import round9 as R9  # noqa: E402

OUT = ROOT / "results/round20"
DOLLARS = 33.0
PER = {"BUILD": ("2017-01-01", "2023-01-01"), "CHECK": ("2023-01-01", "2025-01-01"), "EXAM": ("2025-01-01", "2026-12-01")}
BOTS = {"BTCUSD": "config_btc_keltner", "ETHUSD": "config_eth_keltner"}


def load_h4(sym):
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_h4.csv", parse_dates=["time"])
    d = d[d.time >= "2016-01-01"].sort_values("time").drop_duplicates("time").reset_index(drop=True)
    econ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    rec = d.spread.to_numpy(float) * econ["point"]
    ok = (d.time >= d.time.iloc[-1] - pd.Timedelta(days=365)).to_numpy() & (rec > 0)
    d["sp"] = np.maximum(rec, np.median(rec[ok]) * d.close.to_numpy() / np.median(d.close.to_numpy()[ok]))
    d["ny"] = (d.time.dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
               .dt.tz_convert("America/New_York").dt.tz_localize(None))
    return d.dropna(subset=["ny"]).reset_index(drop=True)


def simulate(sym, variant):
    d = load_h4(sym)
    info = R7.swap_info(sym)
    o, h, l, c, sp = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "sp"))
    t, ny = d.time.to_numpy(), d.ny.to_numpy()
    mid = pd.Series(c).ewm(span=24, adjust=False).mean().to_numpy()
    pc = pd.Series(c).shift(1)
    tr = pd.concat([pd.Series(h) - pd.Series(l), (pd.Series(h) - pc).abs(), (pd.Series(l) - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 24, adjust=False).mean().to_numpy()
    up = mid + 2 * atr
    cross = np.r_[False, (c[1:] > up[1:]) & (c[:-1] <= up[:-1])]
    cross[:100] = False
    rows = []   # (exit time, R) per unit

    def close_unit(u, xp, xj):
        pnl = xp - u["px"] + R7.swap_cost(sym, info, 1, ny[u["e"]], ny[xj], u["px"])
        rows.append((t[xj], pnl / u["dist"], u["kind"]))

    i, n = 0, len(c)
    while i < n - 2:
        if not cross[i]:
            i += 1
            continue
        e = i + 1
        a0 = atr[i]
        base = {"e": e, "px": o[e] + sp[e], "dist": 3 * a0, "kind": "base"}
        base["stop"] = base["px"] - base["dist"]
        units = [base]
        adds, was_up1 = 0, False
        j, end = e, None
        while j < n:
            # stops first, each unit on its own
            for u in list(units):
                if j >= u["e"] and l[j] <= u["stop"]:
                    close_unit(u, u["stop"] if j == u["e"] else min(u["stop"], o[j]), j)
                    units.remove(u)
            if base not in units:
                for u in list(units):
                    close_unit(u, o[j] if j + 1 < n else c[j], j)
                    units.remove(u)
                end = j
                break
            if j + 1 >= n:
                for u in units:
                    close_unit(u, c[j], j)
                end = j
                break
            if c[j] < mid[j]:
                for u in units:
                    close_unit(u, o[j + 1], j + 1)
                end = j + 1
                break
            gain = c[j] - base["px"]
            was_up1 = was_up1 or gain >= a0
            add = False
            if variant == "P1" and adds == 0 and gain >= 2 * a0:
                add = True
            elif variant == "P2" and ((adds == 0 and gain >= 2 * a0) or (adds == 1 and gain >= 4 * a0)):
                add = True
            elif variant == "P3" and adds == 0 and was_up1 and cross[j] and j > e:
                add = True
            if add:
                k = j + 1
                u = {"e": k, "px": o[k] + sp[k], "dist": 3 * atr[j], "kind": "add"}
                u["stop"] = u["px"] - u["dist"]
                units.append(u)
                adds += 1
            j += 1
        i = end if end is not None else n
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    L = ["ROUND 20 - pyramiding on the crypto Keltner bots (plan: results/ROUND20_PLAN.md)", f"$ = R x ${DOLLARS:.0f} per unit.", ""]
    res = {v: [] for v in ("base", "P1", "P2", "P3")}
    for sym in BOTS:
        for v in res:
            res[v] += [(x, r, k) for (x, r, k) in simulate(sym, v if v != "base" else "none")]
    bt = [R9.bot_trades(s) for s in BOTS.values()]
    bot = (np.concatenate([b[0] for b in bt]), np.concatenate([b[1] for b in bt]))
    for per, (a, b) in PER.items():
        m0, s0, d0 = R9.monthly([x for x, _, _ in res["base"]], [r * DOLLARS for _, r, _ in res["base"]], a, b)
        bm, bs, bd = R9.monthly(*bot, a, b)
        L.append(f"  sanity {per}: re-simulated base ${m0:6.1f}/mo Sharpe {s0:4.2f} drop ${d0:6.0f} | bot backtests ${bm:6.1f}/mo "
                 f"Sharpe {bs:4.2f} drop ${bd:6.0f}")
    names = {"P1": "P1 one add-on at +2 ATR", "P2": "P2 add-ons at +2 and +4 ATR", "P3": "P3 add-on at a second breakout"}
    passes = []
    for v, nm in names.items():
        L.append(f"  {nm}")
        ok_all = True
        for per, (a, b) in PER.items():
            if per == "EXAM" and not ok_all:
                L.append("    EXAM : not shown (failed BUILD or CHECK)")
                break
            m0, s0, d0 = R9.monthly([x for x, _, _ in res["base"]], [r * DOLLARS for _, r, _ in res["base"]], a, b)
            mv, sv, dv = R9.monthly([x for x, _, _ in res[v]], [r * DOLLARS for _, r, _ in res[v]], a, b)
            scaled = mv * (d0 / dv) if dv < 0 else np.nan
            ok = mv > m0 if per == "EXAM" else (scaled > m0 and sv > s0)
            ok_all = ok_all and ok
            adds = [r for x, r, k in res[v] if k == "add" and np.datetime64(a) <= x < np.datetime64(b)]
            L.append(f"    {per:5}: base ${m0:6.1f}/mo Sharpe {s0:4.2f} drop ${d0:6.0f} | variant ${mv:6.1f}/mo Sharpe {sv:4.2f} "
                     f"drop ${dv:6.0f} (at base drop ${scaled:6.1f}/mo); add-ons n {len(adds)} avg "
                     f"{(np.mean(adds) if adds else 0):+.2f}R -> {'better' if ok else 'not better'}")
        if ok_all:
            passes.append(nm)
    L.append("")
    L.append(f"PASSES: {len(passes)} -> {', '.join(passes) if passes else 'none'}")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
