"""Round 34: leave (or protect) a trend trade when the timing model says the coming hours are calm.

Plan (written before any result): results/ROUND34_PLAN.md
    python tools/round34.py trade        -> results/round34/<tag>/trades_<SYM>.pkl  (R28_SPX=1.5 for the spread check)
    python tools/round34.py report       -> results/round34/results.txt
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
import round32 as R32  # noqa: E402

R31, R30, R29, R28 = R32.R31, R32.R30, R32.R29, R32.R28
OUT = ROOT / "results/round34"
MARKETS, PER, TAG = R28.MARKETS, R28.PER, R28.TAG
DOLLARS = 33.0
EXITS = ("NORMAL", "CALM-TAKE", "CALM-OUT", "CALM-BE")
SYSTEMS = ("KELTNER-4H", "DONCHIAN-1H")
MIN = np.timedelta64(1, "m")
HOUR = np.timedelta64(1, "h")


def specs_keltner(m):
    last, bh, bl, bc, tc = R32.bars(m, 4)
    mid = pd.Series(bc).ewm(span=24, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 24)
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
        out.append(dict(T=tc[i], j=j, d=d, px=px, risk=risk, kind="held", end=end, tp=None, x=x, fill=fill))
        busy = x
    return out


def specs_donchian(m):
    last, bh, bl, bc, tc = R32.bars(m, 1)
    hh = pd.Series(bh).rolling(360).max().shift(1).to_numpy()
    ll = pd.Series(bl).rolling(360).min().shift(1).to_numpy()
    ema = pd.Series(bc).ewm(span=400, adjust=False).mean().to_numpy()
    a = R32.atr_bars(bh, bl, bc, 14)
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
        tp = px + d * 5 * a[i]
        x, fill = R31.bracket2(m, j, d, px, px - d * risk, tp, m.n - 1)
        out.append(dict(T=tc[i], j=j, d=d, px=px, risk=risk, kind="bracket", end=m.n - 1, tp=tp, x=x, fill=fill))
        busy = x
    return out


def trade(sym):
    t0 = time.time()
    m = R29.Mkt(sym)
    R29._V.pop(sym, None)
    df = pd.read_pickle(R30.OUT / f"rows_{sym}.pkl")
    storms = R32.storm_tables()[sym]
    T = df["T"].to_numpy().astype("datetime64[ns]")
    J = np.searchsorted(m.t, df["tj"].to_numpy().astype("datetime64[ns]"))
    ok = (J < m.n) & (m.t[np.minimum(J, m.n - 1)] == df["tj"].to_numpy().astype("datetime64[ns]"))
    T, J = T[ok], J[ok]
    score = R32.score_at(storms, T)
    per = R30.period(T)
    c30 = np.array([storms[2][p][0.3] if p else np.nan for p in per])
    calm = score < c30
    res = {}
    for sysname, specs in (("KELTNER-4H", specs_keltner(m)), ("DONCHIAN-1H", specs_donchian(m))):
        for ex in EXITS:
            res[(sysname, ex)] = []
        for s in specs:
            j, d, px, risk, x0 = s["j"], s["d"], s["px"], s["risk"], s["x"]
            base_R = R30.rvalue(m, j, x0, d, px, s["fill"], risk)
            res[(sysname, "NORMAL")].append((s["T"], m.t[j], d, base_R, m.t[x0], 0.0))
            a, b = np.searchsorted(J, j, "right"), np.searchsorted(J, x0, "left")      # decision hours strictly inside
            hrs = np.arange(a, b)
            if len(hrs):
                bid = m.c[J[hrs] - 1]
                prof = ((bid - px) if d > 0 else (px - bid - m.sp[J[hrs] - 1])) / risk
                cm = calm[hrs]
                old = T[hrs] >= m.t[j] + 4 * HOUR
            for ex in EXITS[1:]:
                if not len(hrs):
                    res[(sysname, ex)].append((s["T"], m.t[j], d, base_R, m.t[x0], 0.0))
                    continue
                cond = cm & (prof >= 1.0) if ex == "CALM-TAKE" else (cm & old if ex == "CALM-OUT" else cm & (prof > 0))
                if not cond.any():
                    res[(sysname, ex)].append((s["T"], m.t[j], d, base_R, m.t[x0], 0.0))
                    continue
                k = int(J[hrs[int(np.argmax(cond))]])
                if ex in ("CALM-TAKE", "CALM-OUT"):
                    fill = m.o[k] + (m.sp[k] if d < 0 else 0.0)
                    x = k
                elif s["kind"] == "held":
                    st = R31.R30.first_stop(m, k, s["end"] - 1, d, px)
                    if st is not None:
                        x, fill = st, R30.stop_fill(m, st, d, px)
                    else:
                        x, fill = s["end"], m.o[s["end"]] + (m.sp[s["end"]] if d < 0 else 0.0)
                else:
                    x, fill = R31.bracket2(m, k, d, px, px, s["tp"], s["end"])
                res[(sysname, ex)].append((s["T"], m.t[j], d, R30.rvalue(m, j, x, d, px, fill, risk), m.t[x], 1.0))
    (OUT / TAG).mkdir(parents=True, exist_ok=True)
    with open(OUT / TAG / f"trades_{sym}.pkl", "wb") as f:
        pickle.dump({"res": res}, f)
    print(f"{sym} [{TAG}] {time.time() - t0:.0f}s: " + ", ".join(f"{k[0][:4]}/{k[1]} {len(v)}" for k, v in res.items()
                                                               if k[1] == "NORMAL"), flush=True)
    return sym


def load_tag(tag):
    return {s: pickle.load(open(OUT / tag / f"trades_{s}.pkl", "rb")) for s in MARKETS if (OUT / tag / f"trades_{s}.pkl").exists()}


def frame(data, sysname, ex, syms=None, side=None):
    rows = []
    for s, v in data.items():
        if syms and s not in syms:
            continue
        for (T, tj, d, R, tx, ch) in v["res"][(sysname, ex)]:
            if side and d != side:
                continue
            rows.append((s, np.datetime64(T, "ns"), d, R, ch))
    df = pd.DataFrame(rows, columns=["sym", "T", "d", "R", "changed"]).sort_values(["T", "sym"]).reset_index(drop=True)
    df["per"] = R30.period(df["T"].to_numpy().astype("datetime64[ns]"))
    return df


def report():
    pst = R28.pst
    main, x15 = load_tag("today"), load_tag("today_x1.5")
    L = ["Round 34: leave or protect a trend trade when calm hours are predicted (plan: results/ROUND34_PLAN.md). Today's XM "
         "costs; 1R = the 3-ATR stop; $ = R x $33.", ""]
    L.append("A. Candidates (same entries; paired comparison with the normal exit)")
    npass = 0
    for sysname in SYSTEMS:
        base = frame(main, sysname, "NORMAL")
        bx = frame(x15, sysname, "NORMAL")
        for ex in EXITS[1:]:
            v = frame(main, sysname, ex)
            vx = frame(x15, sysname, ex)
            ok_all, lines = True, []
            for p in PER:
                mk = (base.per == p).to_numpy()
                a, b = PER[p]
                dR = v.R.to_numpy()[mk] - base.R.to_numpy()[mk]
                tt = dR.mean() / (dR.std(ddof=1) / np.sqrt(len(dR))) if dR.std(ddof=1) > 0 else 0.0
                Tb = base["T"].to_numpy().astype("datetime64[ns]")[mk]
                sb, sv = pst(Tb, base.R.to_numpy()[mk], a, b), pst(Tb, v.R.to_numpy()[mk], a, b)
                scaled = sv["usd_mo"] * (sb["dd"] / sv["dd"]) if sv["dd"] < 0 else np.inf
                ch = v.changed.to_numpy()[mk].mean()
                if p == "BUILD":
                    lines.append(f"      {p} (in-sample scores): normal {sb['avg']:+.3f}R -> {sv['avg']:+.3f}R; changed {ch:.0%} of trades")
                    continue
                mkx = (bx.per == p).to_numpy()
                dx = vx.R.to_numpy()[(vx.per == p).to_numpy()].mean() - bx.R.to_numpy()[mkx].mean()
                ok = dR.mean() > 0 and (tt >= 2.0 if p == "CHECK" else True) and scaled >= sb["usd_mo"] and (dx > 0 if p == "CHECK" else True)
                ok_all = ok_all and ok
                lines.append(f"      {p}: normal {sb['n']} trades {sb['avg']:+.3f}R ${sb['usd_mo']:+.0f}/mo drop ${sb['dd']:,.0f} | new "
                             f"{sv['avg']:+.3f}R ${sv['usd_mo']:+.0f}/mo drop ${sv['dd']:,.0f} (at equal drop ${scaled:+.0f}) | paired "
                             f"{dR.mean():+.3f}R t {tt:.2f}; changed {ch:.0%} of trades; x1.5 diff {dx:+.3f} -> {'ok' if ok else 'no'}")
            npass += ok_all
            L.append(f"   {sysname:12s} {ex:10s}: {'PASS' if ok_all else 'fail'}")
            L += lines
    L.append("")
    L.append("B. Live-bot look-alikes (unseen years): normal -> each new exit, average R and $/month")
    for sysname, syms, side, nm in (("KELTNER-4H", ["BTCUSD", "ETHUSD"], 1, "Keltner BTC+ETH longs"),
                                    ("DONCHIAN-1H", ["GOLD"], 1, "Donchian gold longs")):
        for p in ("CHECK", "EXAM"):
            parts = []
            for ex in EXITS:
                q = frame(main, sysname, ex, syms, side)
                q = q[q.per == p]
                st = pst(q["T"].to_numpy().astype("datetime64[ns]"), q.R.to_numpy(), *PER[p])
                parts.append(f"{ex} {st.get('avg', np.nan):+.3f}R ${st.get('usd_mo', 0):+.0f}/mo drop ${st.get('dd', 0):,.0f}")
            L.append(f"   {nm:22s} {p}: " + " | ".join(parts))
    L.append("")
    L.append(f"Summary: {npass} of 6 pass.")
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
