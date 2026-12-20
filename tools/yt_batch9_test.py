"""YouTube hunt batch 9 (2026-11-26). Plan: results/yt_hunt/batch9_PLAN.md (written before testing).

  python tools/yt_batch9_test.py     -> results/yt_hunt/batch9_results.txt + batch9_results.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.r24_lib as L                 # noqa: E402
import tools.video_r21_test as E          # noqa: E402
import tools.video_r23_test as R23        # noqa: E402
import tools.yt_batch1_test as B1         # noqa: E402
import tools.yt_batch3_test as B3         # noqa: E402
import tools.yt_batch6_test as B6         # noqa: E402

R23.TFMIN.setdefault("m1", 1)
OUT = ROOT / "results/yt_hunt"
say, tstat = B1.say, B1.tstat
MK = E.MARKETS


def prev(x, k=1):
    return np.r_[np.full(k, np.nan), x[:-k]]


# ------------------------------------------------------------------ 1 VWAP + EMA600(M5) + Alligator
def alligator_vwap(B):
    h, l, c = B["h"], B["l"], B["c"]
    hl2 = (h + l) / 2
    jaw, teeth, lips = prev(L.rma(hl2, 13), 8), prev(L.rma(hl2, 8), 5), prev(L.rma(hl2, 5), 3)
    ema = L.ema(c, 3000 if B["tf"] == 1 else 600)
    vw = R23.vwap_day(B)
    sig = []
    for i in range(3100 if B["tf"] == 1 else 700, B["n"] - 1):
        for d in (1, -1):
            if (c[i] - ema[i]) * d <= 0 or not ((c[i] - teeth[i]) * d > 0 and (c[i - 1] - teeth[i - 1]) * d <= 0):
                continue
            w = slice(i - 15, i)
            rev = (lips[w] < teeth[w]) & (teeth[w] < jaw[w]) if d > 0 else (lips[w] > teeth[w]) & (teeth[w] > jaw[w])
            touch = (l[w] <= vw[w]) if d > 0 else (h[w] >= vw[w])
            if not (rev & touch).any():
                continue
            st = l[i - 14:i + 1].min() if d > 0 else h[i - 14:i + 1].max()
            sig.append((i, d, st, [(2.0, 1.0)], {"in_R": True}))
    return sig


# ------------------------------------------------------------------ 2 ADX trend swing
def adx_swing(B, exit_mode="opp"):
    c, a = B["c"], B["atr"]
    _, _, adx = B3.dmi(B, 14)
    s200 = L.sma(c, 200)
    up = (c > prev(c, 30)) & (adx > 50) & (c > s200)
    dn = (c < prev(c, 30)) & (adx > 50) & (c < s200)
    sig = []
    for i in range(230, B["n"] - 1):
        if not np.isfinite(a[i]):
            continue
        if up[i] and not up[i - 1]:
            sig.append((i, 1, (lambda fp, x=a[i]: fp - 3 * x), [], {}))
        elif dn[i] and not dn[i - 1]:
            sig.append((i, -1, (lambda fp, x=a[i]: fp + 3 * x), [], {}))
    if exit_mode == "opp":
        return sig, (lambda d: dn if d > 0 else up)
    return sig, (lambda d: (c < s200) if d > 0 else (c > s200))


# ------------------------------------------------------------------ 3 RSI / EMA(RSI) cross + engulfing
def rsi_hidden(B):
    o, h, l, c, a = B["o"], B["h"], B["l"], B["c"], B["atr"]
    r = R23.rsi(c, 14)
    er = L.ema(np.nan_to_num(r, nan=50.0), 50)
    bull = (c > o) & (prev(c) < prev(o)) & (c >= prev(o)) & (o <= prev(c))
    bear = (c < o) & (prev(c) > prev(o)) & (c <= prev(o)) & (o >= prev(c))
    sig, i, n = [], 70, B["n"]
    while i < n - 1:
        done = False
        for d, eng in ((1, bull), (-1, bear)):
            if not ((r[i] - er[i]) * d > 0 and (r[i - 1] - er[i - 1]) * d <= 0 and (r[i] - 50) * d > 0 and (er[i] - 50) * d > 0):
                continue
            for k in range(i, min(i + 4, n - 1)):
                if not ((r[k] - er[k]) * d > 0 and (r[k] - 50) * d > 0 and (er[k] - 50) * d > 0):
                    break
                if eng[k] and np.isfinite(a[k]):
                    st = l[k - 4:k + 1].min() - 0.1 * a[k] if d > 0 else h[k - 4:k + 1].max() + 0.1 * a[k]
                    sig.append((k, d, st, [(2.0, 1.0)], {"in_R": True}))
                    break
            done = True
        i += 1
    return sig


# ------------------------------------------------------------------ 4 gold H4 swing breakout
def prev_day_open(B):
    sday = (pd.DatetimeIndex(B["t"]) + pd.Timedelta(hours=7)).normalize()
    s = pd.Series(B["o"], index=sday)
    do = s.groupby(level=0).first()
    pdo = do.shift(1)
    return pdo.reindex(sday).to_numpy()


def gold_swing(B, arm_pct=0.0065, stop_pct=0.005):
    o, h, l, c, sp, n = B["o"], B["h"], B["l"], B["c"], B["sp"], B["n"]
    pdo = prev_day_open(B)
    rows = []
    state = {1: None, -1: None}        # [level, pivot_bar, armed_bar, done]
    for i in range(21, n - 1):
        p = i - 8
        if h[p] > h[p - 12:p].max() and h[p] >= h[p + 1:i + 1].max():
            state[1] = [h[p], p, -1, False]
        if l[p] < l[p - 12:p].min() and l[p] <= l[p + 1:i + 1].min():
            state[-1] = [l[p], p, -1, False]
        for d in (1, -1):
            s = state[d]
            if s is None or s[3] or not np.isfinite(pdo[i]):
                continue
            X = s[0]
            if s[2] < 0:
                far = l[s[1] + 1:i + 1].min() <= X - arm_pct * pdo[i] if d > 0 else h[s[1] + 1:i + 1].max() >= X + arm_pct * pdo[i]
                if far:
                    s[2] = i
                    s.append(pdo[i])
                continue
            k = i                                     # order live from the bar after arming
            if k <= s[2]:
                continue
            hit = (h[k] + sp[k] >= X) if d > 0 else (l[k] <= X)
            if not hit:
                continue
            s[3] = True
            fp = max(X, o[k] + sp[k]) if d > 0 else min(X, o[k])
            sd = stop_pct * s[4]
            st = fp - d * sd
            R, ex = L.walk_custom(B, k, d, fp, st, None, [(fp + d * sd, 0.0), (fp + d * 6 * sd, 1.0)], True)
            if np.isfinite(R):
                rows.append({"ny": pd.Timestamp(B["t"][k]), "dir": d, "R": R, "coin": L.coin_matched(B, k, ex, sd)})
    return rows


def main():
    B1.LINES.clear()
    B1.RES.clear()
    say("HUNT BATCH 9 - results (plan: results/yt_hunt/batch9_PLAN.md)\n")
    say("== 1 VWAP + EMA600 (M5) + Williams Alligator reverse alignment, close back over the teeth, 2R (Trade Pro)")
    for tf in ("m1", "m5"):
        B1.summarize(f"BlfuQ1GmtWw_eg_{tf}", B6.run(["EURUSD", "GBPUSD"], tf, alligator_vwap), f"EURUSD + GBPUSD {tf.upper()} (video)")
        B1.summarize(f"BlfuQ1GmtWw_{tf}", B6.run(MK, tf, alligator_vwap), f"11 markets {tf.upper()}")
    say("\n== 2 ADX > 50 + close above 30 bars ago + SMA200, H1 (Altcoin Pinoy; exits not spoken)")
    for mode, lab in (("opp", "exit on opposite signal, 3 ATR stop"), ("sma", "exit on close back across SMA200, 3 ATR stop")):
        B1.summarize(f"rq1wFHNfCZs_btc_{mode}", B6.run(["BTCUSD"], "h1", lambda B, m=mode: adx_swing(B, m)), f"BTC H1 {lab}")
        B1.summarize(f"rq1wFHNfCZs_{mode}", B6.run(MK, "h1", lambda B, m=mode: adx_swing(B, m)), f"11 markets H1 {lab}")
    say("\n== 3 RSI(14) crosses its EMA(50) above/below 50 + engulfing within 3 bars, 5-bar stop, 2R (RSI Pro via Backtested FX)")
    say("   video's own EURUSD H1 test 2023-11 -> 2026-11: 238 trades, win 31.9%, -20.7%")
    eu = B6.run(["EURUSD"], "h1", rsi_hidden)
    B1.summarize("-f4D_rf64xM_eur", eu, "EURUSD H1 full history")
    B1.summarize("-f4D_rf64xM_eur_3y", [r for r in eu if r["ny"] >= pd.Timestamp("2023-11-01")], "EURUSD H1 2023-11+ (video window)")
    B1.summarize("-f4D_rf64xM", B6.run(MK, "h1", rsi_hidden), "11 markets H1")
    say("\n== 4 Gold H4: 12/8 swing, armed after a 0.65% move away, stop order at the swing, 0.5% stop, 6R, stop to entry at 1R (Transparent Fx)")
    G = R23.load("GOLD", "d1")
    g_atr = float(np.nanmedian(G["atr"] / G["c"]))
    rows_all = []
    for m in MK:
        B = R23.load(m, "h4")
        D = R23.load(m, "d1")
        k = 1.0 if m == "GOLD" else float(np.nanmedian(D["atr"] / D["c"])) / g_atr
        rows = gold_swing(B, 0.0065 * k, 0.005 * k)
        for r in rows:
            r.update(market=m, tf="H4")
        rows_all += rows
        if m == "GOLD":
            B1.summarize("B60b_zN-3nE_gold", rows, "GOLD H4 (video)")
            gd = pd.DataFrame(rows)
            gd = gd[gd.ny >= "2021-11-01"]
            n_, mu, tt = tstat(gd.R)
            say(f"      last 5 years (video window): {n_} trades, avg {mu:+.3f}R, t {tt:+.1f}")
    B1.summarize("B60b_zN-3nE", rows_all, "11 markets H4 (distances scaled by daily ATR%)")
    df = pd.DataFrame(rows_all)
    g = df.groupby(df.ny.dt.normalize()).R.sum()
    n_, mu, tt = tstat(g)
    say(f"      grouped by day (overlapping trades): {n_} days, avg {mu:+.3f}R per day, t {tt:+.1f}")
    (OUT / "batch9_results.txt").write_text("\n".join(B1.LINES), encoding="utf-8")
    (OUT / "batch9_results.json").write_text(json.dumps(B1.RES, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
