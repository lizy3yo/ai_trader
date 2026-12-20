"""Round 32: let round 31's "storm is coming" timing score choose when trend systems enter (direction stays with price).

Plan (written before any result): results/ROUND32_PLAN.md
    python tools/round32.py trade        -> results/round32/<tag>/sys_<SYM>.pkl   (KELTNER-4H and DONCHIAN-1H, all 10 markets)
    R28_SPX=1.5 python tools/round32.py trade
    python tools/round32.py report       -> results/round32/results.txt
"""
from __future__ import annotations

import os
import pickle
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import round31 as R31  # noqa: E402

R30, R29, R28 = R31.R30, R31.R29, R31.R28
OUT = ROOT / "results/round32"
MARKETS, PER, TAG = R28.MARKETS, R28.PER, R28.TAG
DOLLARS = 33.0
MIN = np.timedelta64(1, "m")
HOUR = np.timedelta64(1, "h")
SYSTEMS = ("KELTNER-4H", "DONCHIAN-1H", "LIVE BOTS")
FILTERS = ("STORM-ONLY", "NOT-CALM")
LIVE = {"config": "GOLD", "config_btc_keltner": "BTCUSD", "config_eth_keltner": "ETHUSD"}
TEST = ("CHECK", "EXAM")


def bars(m, hours):
    key = m.t.astype("datetime64[h]").astype(np.int64) // hours
    cut = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[cut[1:], m.n] - 1
    return (last, np.maximum.reduceat(m.h, cut), np.minimum.reduceat(m.l, cut), m.c[last], m.t[last] + MIN)


def atr_bars(bh, bl, bc, n):
    pc = np.r_[np.nan, bc[:-1]]
    tr = np.fmax(bh - bl, np.fmax(np.abs(bh - pc), np.abs(bl - pc)))
    tr[0] = bh[0] - bl[0]
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def keltner(m):
    last, bh, bl, bc, tc = bars(m, 4)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = atr_bars(bh, bl, bc, 24)
    up, dn = mid + 2 * a, mid - 2 * a
    cu = np.r_[False, (bc[1:] > up[1:]) & (bc[:-1] <= up[:-1])]
    cd = np.r_[False, (bc[1:] < dn[1:]) & (bc[:-1] >= dn[:-1])]
    cu[:100] = cd[:100] = False
    out, busy = [], -1
    for i in np.flatnonzero(cu | cd):
        j = last[i] + 1
        if j >= m.n - 1 or j <= busy:
            continue
        d = 1 if cu[i] else -1
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        risk = 3 * a[i]
        cond = (bc[i + 1:] < mid[i + 1:]) if d > 0 else (bc[i + 1:] > mid[i + 1:])
        end = min(last[i + 1 + int(np.argmax(cond))] + 1, m.n - 1) if cond.any() else m.n - 1
        x, fill = R30.held(m, j, d, px, risk, end)
        out.append((tc[i], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], risk / px))
        busy = x
    return out


def donchian(m):
    last, bh, bl, bc, tc = bars(m, 1)
    hh = pd.Series(bh).rolling(360).max().shift(1).to_numpy()
    ll = pd.Series(bl).rolling(360).min().shift(1).to_numpy()
    ema = pd.Series(bc).ewm(span=400, adjust=False).mean().to_numpy()
    a = atr_bars(bh, bl, bc, 14)
    bu = np.r_[False, (bc[:-1] <= hh[:-1]) & (bc[1:] > hh[1:])] & (bc > ema)
    bd = np.r_[False, (bc[:-1] >= ll[:-1]) & (bc[1:] < ll[1:])] & (bc < ema)
    bu[:2010] = bd[:2010] = False
    out, busy = [], -1
    for i in np.flatnonzero(bu | bd):
        j = last[i] + 1
        if j >= m.n - 1 or j <= busy:
            continue
        d = 1 if bu[i] else -1
        px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
        risk = 3 * a[i]
        x, fill = R31.bracket2(m, j, d, px, px - d * risk, px + d * 5 * a[i], m.n - 1)
        out.append((tc[i], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], risk / px))
        busy = x
    return out


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    res = {"KELTNER-4H": keltner(m), "DONCHIAN-1H": donchian(m)}
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"sys_{sym}.pkl", "wb") as f:
        pickle.dump(res, f)
    print(f"{sym} [{TAG}] {', '.join(f'{k} {len(v)}' for k, v in res.items())} in {time.time() - t0:.0f}s", flush=True)
    return sym


# ------------------------------------------------------------------ storm scores
def storm_tables():
    S = pickle.load(open(R31.OUT / "scores.pkl", "rb"))["scores"]
    out = {}
    for s in MARKETS:
        T = pd.read_pickle(R30.OUT / f"rows_{s}.pkl")["T"].to_numpy().astype("datetime64[ns]")
        sc = S[s]["TIMING"]
        ok = np.isfinite(sc)
        T, sc = T[ok], sc[ok]
        cuts = {}
        for p, before in (("BUILD", "2023-01-01"), ("CHECK", "2023-01-01"), ("EXAM", "2025-01-01")):
            x = sc[T < np.datetime64(before)]
            cuts[p] = {q: float(np.quantile(x, q)) for q in (0.3, 1 / 3, 2 / 3, 0.7)}
        out[s] = (T, sc, cuts)
    return out


def score_at(tab, when):
    T, sc, _ = tab
    k = np.searchsorted(T, np.asarray(when, "datetime64[ns]"), "right") - 1
    ok = (k >= 0) & ((np.asarray(when, "datetime64[ns]") - T[np.maximum(k, 0)]) <= HOUR)
    return np.where(ok, sc[np.maximum(k, 0)], np.nan)


def live_trades():
    out = {}
    for stem, sym in LIVE.items():
        t = pd.read_csv(ROOT / f"data/backtests/{stem}.csv")
        t = t[(t["mode"] == "backtest") & (t.risk_amount > 0)].copy()
        ny = (pd.to_datetime(t.open_time).dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
              .dt.tz_convert("America/New_York").dt.tz_localize(None))
        t["T"] = ny
        t = t.dropna(subset=["T"])
        t = t[t["T"] >= "2017-01-01"]
        out[sym] = [(np.datetime64(a, "ns"), None, 1 if str(dd).lower().startswith(("b", "l")) else -1, float(p / r), None, 0.0)
                    for a, dd, p, r in zip(t["T"], t["direction"], t["pnl"], t["risk_amount"])]
    return out


# ------------------------------------------------------------------ report
def collect(system, tag, storms):
    """Per trade: period, market, R, storm score, per-period cut-offs."""
    rows = []
    if system == "LIVE BOTS":
        src = live_trades()
        for sym, tr in src.items():
            for x in tr:
                rows.append((sym, x[0], x[3]))
    else:
        for sym in MARKETS:
            p = OUT / tag / f"sys_{sym}.pkl"
            if not p.exists():
                continue
            for x in pickle.load(open(p, "rb"))[system]:
                rows.append((sym, np.datetime64(x[0], "ns"), x[3]))
    df = pd.DataFrame(rows, columns=["sym", "T", "R"])
    df["per"] = R30.period(df["T"].to_numpy().astype("datetime64[ns]"))
    df["score"] = np.nan
    for sym, q in df.groupby("sym"):
        df.loc[q.index, "score"] = score_at(storms[sym], q["T"].to_numpy())
    for nm, qq in (("c30", 0.3), ("c33", 1 / 3), ("c67", 2 / 3), ("c70", 0.7)):
        df[nm] = [storms[s][2][p][qq] if p else np.nan for s, p in zip(df["sym"], df["per"])]
    return df


def keep_mask(df, flt):
    return (df["score"] >= df["c70"]) if flt == "STORM-ONLY" else (df["score"] >= df["c30"])


def report():
    pst = R28.pst
    rng = np.random.default_rng(32)
    storms = storm_tables()
    L = ["Round 32: the storm score chooses when trend systems enter (plan: results/ROUND32_PLAN.md). Today's XM costs; "
         "$ = R x $33.", ""]
    data = {s: collect(s, "today", storms) for s in SYSTEMS}
    x15 = {s: collect(s, "today_x1.5", storms) for s in SYSTEMS[:2]}
    L.append("A. Average R per trade by the storm score at entry (thirds: calm / middle / storm; cut-offs from earlier years)")
    for s, df in data.items():
        for p in PER:
            q = df[(df.per == p) & df.score.notna()]
            parts = []
            for nm, mk in (("calm", q.score < q.c33), ("middle", (q.score >= q.c33) & (q.score < q.c67)),
                           ("storm", q.score >= q.c67)):
                parts.append(f"{nm} {mk.sum():4d} trades {q.R[mk].mean():+.3f}R")
            tag = "in-sample scores" if p == "BUILD" else "unseen"
            L.append(f"   {s:12s} {p:5s} ({tag:16s}): all {len(q):4d} trades {q.R.mean():+.3f}R | " + " | ".join(parts)
                     + f" | no score: {int(((df.per == p) & df.score.isna()).sum())}")
    L.append("")
    L.append("B. The 6 candidates (gate in BOTH 2023-24 and 2025-26)")
    rows = []
    for s, df in data.items():
        for flt in FILTERS:
            ok_all, parts = True, []
            for p in TEST:
                q = df[(df.per == p) & df.score.notna()].sort_values("T")
                k = keep_mask(q, flt).to_numpy()
                Rk, Rr = q.R.to_numpy()[k], q.R.to_numpy()[~k]
                c1 = len(Rk) >= 3 and len(Rr) >= 3 and Rk.mean() > Rr.mean()
                draws = np.array([q.R.to_numpy()[rng.choice(len(q), k.sum(), replace=False)].mean() for _ in range(1000)])
                beat = float((draws < Rk.mean()).mean()) if len(Rk) else 0.0
                a, b = PER[p]
                T = q["T"].to_numpy().astype("datetime64[ns]")
                sa, sk = pst(T, q.R.to_numpy(), a, b), pst(T[k], Rk, a, b)
                scaled = sk["usd_mo"] * (sa["dd"] / sk["dd"]) if sk.get("dd", 0) < 0 else np.inf
                c3 = scaled >= sa["usd_mo"]
                c4 = True
                if s in x15:
                    qx = x15[s][(x15[s].per == p) & x15[s].score.notna()]
                    kx = keep_mask(qx, flt).to_numpy()
                    c4 = qx.R.to_numpy()[kx].mean() > qx.R.to_numpy()[~kx].mean()
                ok = c1 and beat >= 0.95 and c3 and c4
                ok_all = ok_all and ok
                parts.append(f"{p}: kept {k.sum()} of {len(q)} avg {Rk.mean():+.3f}R vs removed {Rr.mean():+.3f}R, random "
                             f"{draws.mean():+.3f}R (beat {beat:.0%}); $/month all {sa['usd_mo']:+.0f} -> kept {sk['usd_mo']:+.0f} "
                             f"(at equal drop {scaled:+.0f}); drop {sa['dd']:,.0f} -> {sk['dd']:,.0f}; x1.5 ok {c4} -> "
                             f"{'ok' if ok else 'no'}")
            rows.append((s, flt, ok_all))
            L.append(f"   {s:12s} {flt:10s}: {'PASS' if ok_all else 'fail'}")
            for x in parts:
                L.append(f"      {x}")
    L.append("")
    L.append("C. Each live bot before / after (unseen years, $ at $33 a trade)")
    df = data["LIVE BOTS"]
    for sym in LIVE.values():
        for p in TEST:
            q = df[(df.sym == sym) & (df.per == p)]
            qs = q[q.score.notna()]
            a, b = PER[p]
            line = []
            for nm, mk in (("all", np.ones(len(qs), bool)), ("STORM-ONLY", keep_mask(qs, "STORM-ONLY").to_numpy()),
                           ("NOT-CALM", keep_mask(qs, "NOT-CALM").to_numpy())):
                st = pst(qs["T"].to_numpy().astype("datetime64[ns]")[mk], qs.R.to_numpy()[mk], a, b)
                line.append(f"{nm} {st.get('n', 0)} trades {st.get('avg', np.nan):+.3f}R ${st.get('usd_mo', 0):+.0f}/mo "
                            f"drop ${st.get('dd', 0):,.0f}")
            L.append(f"   {sym:7s} {p}: " + " | ".join(line) + f" (no score {int(q.score.isna().sum())})")
    L.append("")
    L.append(f"Summary: {sum(r[2] for r in rows)} of {len(rows)} pass.")
    txt = "\n".join(L)
    (OUT / "results.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    cmd = sys.argv[1]
    t0 = time.time()
    if cmd == "trade":
        syms = sys.argv[2:] or MARKETS
        with Pool(min(3, len(syms))) as p:
            for _ in p.imap_unordered(trade, syms):
                pass
        print(f"trade [{TAG}] done in {time.time() - t0:.0f}s", flush=True)
    else:
        report()
