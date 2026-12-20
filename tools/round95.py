"""Round 95: the user's chart - sell the pullback retest of the EMA 8/13/21 ribbon (GOLD 1-minute).

  python tools/round95.py pull      -> results/round95/gold_m1_recent.csv  (read-only MT5 copy, server time)
  python tools/round95.py replay    -> A. the user's week + chart  (results/round95/replay.png)
  python tools/round95.py history   -> B. 2017-26 at today's XM costs
Plan: results/ROUND95_PLAN.md. No orders, no account changes; live bots untouched.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
OUT = ROOT / "results/round95"
OUT.mkdir(parents=True, exist_ok=True)
DOL = 33.0
HOLD = 240
WIN = 15
EXITS = ("X1 1R", "X2 2R", "X3 ride")
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def atr14(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).rolling(14).mean().to_numpy()


# ------------------------------------------------------------------ signals (fixed rule, plan section "The rule")
def signals(o, h, l, c):
    e8, e13, e21, e200 = ema(c, 8), ema(c, 13), ema(c, 21), ema(c, 200)
    a = atr14(h, l, c)
    dn = (e8 < e13) & (e13 < e21) & (e21 < e200)
    up = (e8 > e13) & (e13 > e21) & (e21 > e200)
    n = len(c)
    out = []                                   # (arm_i, sig_i, side, extreme)
    H, Lo, C, O = h.tolist(), l.tolist(), c.tolist(), o.tolist()
    E8, E21, E200 = e8.tolist(), e21.tolist(), e200.tolist()
    DN, UP = dn.tolist(), up.tolist()
    s_arm, s_ext, b_arm, b_ext = -1, 0.0, -1, 0.0
    for i in range(201, n - 1):
        # shorts: retest of EMA21 from below in a stacked downtrend
        if s_arm >= 0:
            if H[i] > s_ext:
                s_ext = H[i]
            if C[i] > E200[i] or i - s_arm > WIN:
                s_arm = -1
            elif C[i] < E8[i] and C[i] < O[i] and i > s_arm:
                out.append((s_arm, i, -1, s_ext))
                s_arm = -1
        if s_arm < 0 and DN[i - 1] and H[i] >= E21[i]:
            s_arm, s_ext = i, H[i]
        # longs: the mirror
        if b_arm >= 0:
            if Lo[i] < b_ext:
                b_ext = Lo[i]
            if C[i] < E200[i] or i - b_arm > WIN:
                b_arm = -1
            elif C[i] > E8[i] and C[i] > O[i] and i > b_arm:
                out.append((b_arm, i, 1, b_ext))
                b_arm = -1
        if b_arm < 0 and UP[i - 1] and Lo[i] <= E21[i]:
            b_arm, b_ext = i, Lo[i]
    S = pd.DataFrame(out, columns=["arm", "sig", "d", "ext"]).sort_values("sig").reset_index(drop=True)
    return S, e8, e13, e21, e200, a


# ------------------------------------------------------------------ exits (vectorised, chunks)
def simulate(o, h, l, c, sp, e21, a, S, mult=1.0):
    """R for each signal and exit; entry at the next open. Shorts fill at the bid, exit at the ask (longs mirror)."""
    n = len(c)
    sp = sp * mult
    res = {x: (np.full(len(S), np.nan), np.zeros(len(S), np.int64)) for x in EXITS}
    risk_all = np.full(len(S), np.nan)
    spshare = np.full(len(S), np.nan)
    k = np.arange(HOLD)
    for c0 in range(0, len(S), 10000):
        s = S.iloc[c0:c0 + 10000]
        d = s.d.to_numpy()
        j = s.sig.to_numpy() + 1
        ok = j + HOLD < n
        jj = np.where(ok, j, 0)
        px = o[jj] + np.where(d > 0, sp[jj], 0.0)
        aa = a[s.sig.to_numpy()]
        stop = s.ext.to_numpy() - d * 0.1 * aa
        far = (px - stop) * d < 0.5 * aa
        stop = np.where(far, px - d * 0.5 * aa, stop)
        risk = (px - stop) * d
        risk_all[c0:c0 + len(s)] = np.where(ok, risk, np.nan)
        spshare[c0:c0 + len(s)] = np.where(ok, sp[jj] / risk, np.nan)
        W = jj[:, None] + k[None, :]
        Wsp = sp[W]
        # exit-side prices: longs exit at the bid (raw), shorts at the ask (raw + spread)
        add = np.where(d[:, None] < 0, Wsp, 0.0)
        Ho, Lw, Op, Cl = h[W] + add, l[W] + add, o[W] + add, c[W] + add
        D = d[:, None]
        hit_s = np.where(D > 0, Lw <= stop[:, None], Ho >= stop[:, None])
        fs = np.where(hit_s.any(1), hit_s.argmax(1), HOLD)
        for x in EXITS:
            if x == "X3 ride":
                cross = np.where(D > 0, c[W] < e21[W], c[W] > e21[W])
                cross[:, -1] = False
                fr = np.where(cross.any(1), cross.argmax(1), HOLD)
                st = fs <= fr                       # stop first (same bar: the stop is intra-bar, before the close)
                ex_i = np.where(st, fs, np.minimum(fr + 1, HOLD - 1))
                rows = np.arange(len(s))
                gap = Op[rows, np.minimum(fs, HOLD - 1)]
                sfill = np.where(D[:, 0] > 0, np.minimum(gap, stop), np.maximum(gap, stop))
                sfill = np.where(fs == 0, stop, sfill)
                rfill = Op[rows, np.minimum(fr + 1, HOLD - 1)]
                tfill = Cl[rows, HOLD - 1]
                xp = np.where(st & (fs < HOLD), sfill, np.where(fr < HOLD, rfill, tfill))
                ex_i = np.where(st & (fs < HOLD), fs, np.where(fr < HOLD, np.minimum(fr + 1, HOLD - 1), HOLD - 1))
            else:
                m = 1.0 if x == "X1 1R" else 2.0
                tgt = px + d * m * risk
                hit_t = np.where(D > 0, Ho >= tgt[:, None], Lw <= tgt[:, None])
                hit_t[:, 0] = False                 # targets count from the next minute
                ft = np.where(hit_t.any(1), hit_t.argmax(1), HOLD)
                rows = np.arange(len(s))
                gap = Op[rows, np.minimum(fs, HOLD - 1)]
                sfill = np.where(D[:, 0] > 0, np.minimum(gap, stop), np.maximum(gap, stop))
                sfill = np.where(fs == 0, stop, sfill)
                tgap = Op[rows, np.minimum(ft, HOLD - 1)]
                tfill = np.where(D[:, 0] > 0, np.maximum(tgap, tgt), np.minimum(tgap, tgt))
                st = (fs <= ft) & (fs < HOLD)
                tg = (ft < fs) & (ft < HOLD)
                xp = np.where(st, sfill, np.where(tg, tfill, Cl[rows, HOLD - 1]))
                ex_i = np.where(st, fs, np.where(tg, ft, HOLD - 1))
            R = (xp - px) * d / risk
            res[x][0][c0:c0 + len(s)] = np.where(ok, R, np.nan)
            res[x][1][c0:c0 + len(s)] = jj + ex_i
    return res, risk_all, spshare


def one_position(S, exit_idx, mask):
    """Take a signal only if it was armed after the previous trade ended (plan: one trade at a time)."""
    keep = np.zeros(len(S), bool)
    last = -1
    arm, sig = S.arm.to_numpy(), S.sig.to_numpy()
    for i in np.flatnonzero(mask):
        if arm[i] > last:
            keep[i] = True
            last = exit_idx[i]
    return keep


def st(r):
    r = r[np.isfinite(r)]
    if len(r) < 2:
        return len(r), np.nan, np.nan, np.nan
    return len(r), r.mean(), r.mean() / r.std(ddof=1) * np.sqrt(len(r)), (r > 0).mean()


# ------------------------------------------------------------------ pull (read-only)
def pull():
    import MetaTrader5 as mt5
    from datetime import datetime, timezone
    from bot import mt5_client as mc
    from bot.config import load_config
    mc.connect(load_config().mt5)
    mc.ensure_symbol("GOLD")
    r = mt5.copy_rates_range("GOLD", mt5.TIMEFRAME_M1, datetime(2026, 11, 16, tzinfo=timezone.utc),
                             datetime(2026, 12, 7, tzinfo=timezone.utc))
    mc.shutdown()
    d = pd.DataFrame(r)
    d["time"] = pd.to_datetime(d["time"], unit="s")
    d[["time", "open", "high", "low", "close", "tick_volume", "spread"]].to_csv(OUT / "gold_m1_recent.csv", index=False)
    print(f"GOLD: {len(d):,} bars {d.time.iloc[0]} -> {d.time.iloc[-1]}")


# ------------------------------------------------------------------ A. replay on the user's week
def replay():
    d = pd.read_csv(OUT / "gold_m1_recent.csv", parse_dates=["time"])
    t = d.time.to_numpy()
    o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    sp = d.spread.to_numpy(float) * 0.01
    S, e8, e13, e21, e200, a = signals(o, h, l, c)
    res, risk, sps = simulate(o, h, l, c, sp, e21, a, S)
    T = t[S.sig.to_numpy()]
    wk = (T >= np.datetime64("2026-11-23")) & (T < np.datetime64("2026-12-06"))
    say("A. Replay - the same fixed rule on the user's chart, GOLD 1-minute, server time, the bars' own spreads")
    say(f"   median spread ${np.median(sp[sp > 0]):.2f} an ounce; median stop ${np.nanmedian(risk[wk]):.2f}; "
        f"spread = {np.nanmedian(sps[wk]) * 100:.0f}% of the stop (paid on every trade before it can win)")
    for x in EXITS:
        R, X = res[x]
        keep = one_position(S, X, wk & np.isfinite(R))
        r = R[keep]
        day = keep & (T >= np.datetime64("2026-12-04")) & (T < np.datetime64("2026-12-05"))
        days = len(np.unique(T[keep].astype("datetime64[D]")))
        say(f"   {x}: two weeks 23 Nov - 4 Dec: {keep.sum()} trades ({keep.sum() / max(days, 1):.0f} a day), "
            f"{(r > 0).sum()} won / {(r <= 0).sum()} lost, ${r.sum() * DOL:+,.0f} in total (${r.mean() * DOL:+.2f} a trade)"
            f" | 4 Dec alone: {day.sum()} trades, ${R[day].sum() * DOL:+,.0f}")
    # the screenshot window
    a0, a1 = np.datetime64("2026-12-04T03:35"), np.datetime64("2026-12-04T04:25")
    R2, X2 = res["X2 2R"]
    keep2 = one_position(S, X2, np.isfinite(R2) & wk)
    inwin = np.flatnonzero(keep2 & (T >= a0) & (T <= a1))
    say("   Screenshot window 4 Dec 03:35-04:25 (exit X2 2R):")
    for i in inwin:
        dd = "SELL" if S.d[i] < 0 else "BUY"
        say(f"     {pd.Timestamp(T[i] + np.timedelta64(1, 'm')):%H:%M} {dd} -> {R2[i]:+.2f}R = ${R2[i] * DOL:+.2f} "
            f"(out {pd.Timestamp(t[X2[i]]):%H:%M})")
    chart(d, t, o, h, l, c, e8, e13, e21, e200, S, R2, X2, keep2, a0, a1, T)
    (OUT / "replay.txt").write_text("\n".join(L), encoding="utf-8")


def chart(d, t, o, h, l, c, e8, e13, e21, e200, S, R2, X2, keep2, a0, a1, T):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    w0, w1 = np.datetime64("2026-12-04T00:00"), np.datetime64("2026-12-05T00:00")
    fig, (ax, ax2, ax3) = plt.subplots(3, 1, figsize=(15, 13), gridspec_kw={"height_ratios": [3, 2, 1.6]})
    for axx, (b0, b1), title in ((ax, (a0, a1), "Your screenshot window - every signal of the same rule (2R exit)"),
                                 (ax2, (w0, w1), "The whole of 4 Dec - same rule, every signal")):
        ii = np.flatnonzero((t >= b0) & (t <= b1))
        x = np.arange(len(ii))
        col = np.where(c[ii] >= o[ii], "#26a69a", "#ef5350")
        axx.vlines(x, l[ii], h[ii], color=col, lw=0.8)
        axx.bar(x, np.abs(c[ii] - o[ii]) + 1e-9, bottom=np.minimum(o[ii], c[ii]), color=col, width=0.7)
        for e, cc, lab in ((e8, "#e6c200", "EMA 8"), (e13, "#2e7d32", "EMA 13"), (e21, "#8b1a1a", "EMA 21"),
                           (e200, "#111111", "EMA 200")):
            axx.plot(x, e[ii], color=cc, lw=1, label=lab)
        pos = {int(g): q for q, g in enumerate(ii)}
        wins = losses = 0
        for i in np.flatnonzero(keep2 & (T >= b0) & (T <= b1)):
            j = int(S.sig[i]) + 1
            if j not in pos:
                continue
            win = R2[i] > 0
            wins += win
            losses += not win
            mk = "v" if S.d[i] < 0 else "^"
            yy = h[j] + 0.3 if S.d[i] < 0 else l[j] - 0.3
            axx.plot(pos[j], yy, mk, color="#1565c0" if win else "#d81b60", ms=10 if axx is ax else 6)
            xe = pos.get(int(X2[i]))
            if xe is not None and axx is ax:
                axx.annotate(f"{R2[i] * DOL:+.0f} \\$", (pos[j], yy), textcoords="offset points",
                             xytext=(0, 12 if S.d[i] < 0 else -18), ha="center", fontsize=9,
                             color="#1565c0" if win else "#d81b60")
        tot = R2[keep2 & (T >= b0) & (T <= b1)].sum() * DOL
        sg = "+" if tot >= 0 else "-"
        axx.set_title(f"{title}: {wins} won (blue), {losses} lost (pink), {sg}\\${abs(tot):,.0f} at \\$33 a trade",
                      fontsize=11)
        step = max(1, len(ii) // 12)
        axx.set_xticks(x[::step])
        axx.set_xticklabels([pd.Timestamp(v).strftime("%H:%M") for v in t[ii][::step]], fontsize=8)
        axx.grid(alpha=0.2)
    ax.legend(loc="upper right", fontsize=8)
    # running total over the two weeks, 4 Dec shaded
    q = np.flatnonzero(keep2)
    q = q[np.argsort(T[q])]
    cum = np.cumsum(R2[q]) * DOL
    ax3.plot(np.arange(1, len(q) + 1), cum, color="#37474f", lw=1.4)
    on4 = (T[q] >= w0) & (T[q] < w1)
    if on4.any():
        k0, k1 = np.flatnonzero(on4)[[0, -1]] + 1
        ax3.axvspan(k0, k1, color="#1565c0", alpha=0.12, label="4 Dec (your screenshot day)")
    ax3.axhline(0, color="#999999", lw=0.8)
    ax3.set_xlabel("trade number, 23 Nov - 4 Dec 2026 (10 trading days)", fontsize=9)
    ax3.set_ylabel("running total, \\$", fontsize=9)
    ax3.set_title(f"Every trade of the same rule over two weeks: {len(q)} trades, "
                  f"{'+' if cum[-1] >= 0 else '-'}\\${abs(cum[-1]):,.0f}", fontsize=11)
    ax3.legend(loc="lower left", fontsize=8)
    ax3.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(OUT / "replay.png", dpi=110)


# ------------------------------------------------------------------ B. 2017-26 history
def history():
    os.environ["R27_MODE"] = "today"
    import round27 as R27
    R27.apply("today")
    import intraday_r6 as R6
    M = R6.load_min("GOLD")
    t, o, h, l, c, sp = M["t"], M["o"], M["h"], M["l"], M["c"], M["sp"]
    S, e8, e13, e21, e200, a = signals(o, h, l, c)
    T = t[S.sig.to_numpy()]
    yr = pd.DatetimeIndex(T).year.to_numpy()
    mins = pd.DatetimeIndex(T).hour.to_numpy() * 60 + pd.DatetimeIndex(T).minute.to_numpy()
    per = {"BUILD": (yr >= 2017) & (yr <= 2022), "CHECK": (yr >= 2023) & (yr <= 2024), "EXAM": yr >= 2025}
    lnny = (mins >= 180) & (mins < 720)
    runs = {"today": simulate(o, h, l, c, sp, e21, a, S, 1.0), "1.5x": simulate(o, h, l, c, sp, e21, a, S, 1.5),
            "no costs": simulate(o, h, l, c, sp, e21, a, S, 0.0)}
    tdays = {p: len(np.unique(M["date"][(pd.DatetimeIndex(t).year >= {"BUILD": 2017, "CHECK": 2023, "EXAM": 2025}[p]) &
                                        (pd.DatetimeIndex(t).year <= {"BUILD": 2022, "CHECK": 2024, "EXAM": 2026}[p])]))
             for p in per}
    say()
    say("B. 2017-26, GOLD 1-minute, New York clock, today's XM spread (round 27), $33 a trade")
    _, risk, sps = runs["today"]
    say(f"   {len(S):,} signals; median stop ${np.nanmedian(risk):.2f} an ounce; spread = "
        f"{np.nanmedian(sps) * 100:.0f}% of the stop")
    sides = {"both": np.ones(len(S), bool), "shorts": S.d.to_numpy() < 0, "longs": S.d.to_numpy() > 0}
    passed = []
    for x in EXITS:
        for sd, smask in sides.items():
            line, ok_all = [], True
            for hrs, hmask in (("all hours", np.ones(len(S), bool)), ("London-NY", lnny)):
                cells = []
                for mode in ("today", "1.5x", "no costs"):
                    res = runs[mode][0]
                    R, X = res[x]
                    keep = one_position(S, X, smask & hmask & np.isfinite(R))
                    for p in ("BUILD", "CHECK", "EXAM"):
                        n, m, tt, w = st(R[keep & per[p]])
                        cells.append((hrs, mode, p, n, m, tt, w))
                line.append(cells)
            cells = line[0]
            g = {(mo, p): (n, m, tt, w) for _, mo, p, n, m, tt, w in cells}
            b = g[("today", "BUILD")]
            ok_all = (b[0] >= 300 and b[1] > 0 and b[2] >= 2 and g[("today", "CHECK")][1] > 0 and
                      g[("today", "EXAM")][1] > 0 and all(g[("1.5x", p)][1] > 0 for p in per))
            if ok_all:
                passed.append((x, sd))
            say(f"   {x:8s} {sd:6s} all hours: " + " | ".join(
                f"{p} n {g[('today', p)][0]:,} win {g[('today', p)][3] * 100:.0f}% {g[('today', p)][1]:+.3f}R "
                f"(t {g[('today', p)][2]:+.1f}, ${g[('today', p)][1] * DOL:+.2f} a trade, "
                f"${g[('today', p)][1] * DOL * g[('today', p)][0] / tdays[p]:+.1f} a day)" for p in per))
            say(f"   {'':15s} no costs: " + " | ".join(f"{p} {g[('no costs', p)][1]:+.3f}R" for p in per) +
                "   1.5x spread: " + " | ".join(f"{p} {g[('1.5x', p)][1]:+.3f}R" for p in per) +
                f"   -> {'PASS' if ok_all else 'fail'}")
            g2 = {(mo, p): (n, m) for _, mo, p, n, m, tt, w in line[1]}
            say(f"   {'':15s} London-NY only: " + " | ".join(
                f"{p} n {g2[('today', p)][0]:,} {g2[('today', p)][1]:+.3f}R (no costs {g2[('no costs', p)][1]:+.3f})"
                for p in per))
    say(f"   Gate: {len(passed)} of 9 pass" + (f": {passed}" if passed else ""))
    (OUT / "history.txt").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    {"pull": pull, "replay": replay, "history": history}[sys.argv[1]]()
