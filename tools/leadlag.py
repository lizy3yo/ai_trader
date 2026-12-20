"""Cross-market lead-lag on daily bars (plan: results/LEADLAG_PLAN.md, written before any result).

  python tools/leadlag.py   -> data/adaptive/leadlag_trades.pkl, results/leadlag.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.scalp_search import stats               # noqa: E402

FX = ["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]
METALS = ["GOLD", "SILVER"]
CRYPTO = ["BTCUSD", "ETHUSD"]
IDX = ["US500Cash", "US100Cash", "US30Cash", "US2000Cash", "GER40Cash", "UK100Cash", "FRA40Cash", "EU50Cash",
       "JP225Cash", "HK50Cash", "AUS200Cash"]
MARKETS = FX + METALS + CRYPTO + IDX
GROUP = {**{s: "FX" for s in FX}, **{s: "MET" for s in METALS}, **{s: "CRY" for s in CRYPTO}, **{s: "IDX" for s in IDX}}
PER = {"build": ("2011-01-01", "2019-01-01"), "check": ("2019-01-01", "2023-01-01"), "exam": ("2023-01-01", "2027-01-01")}
LS, HS, MODES = (1, 5), (1, 5), (("follow", 1), ("fade", -1))


def atr(o, h, l, c, n=20):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    return pd.Series(tr).rolling(n).mean().to_numpy()


def spread_model(sym, rel):
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_h1.csv", parse_dates=["time"])
    d = d[d.time >= "2023-01-01"]
    pt = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())["point"]
    s = d.spread.astype(float) * pt
    if rel:
        s = s / d.close
    day = d.time.dt.normalize()
    g = pd.DataFrame({"day": day, "s": s}).groupby("day").s
    first, last = g.first(), g.last()
    return float(first[first > 0].median()) * 1.1, float(last[last > 0].median()) * 1.1


def load(sym):
    rel = sym not in FX
    d = pd.read_csv(ROOT / f"data/{sym.lower()}_d1.csv", parse_dates=["time"])
    d = d[d.time >= "2009-06-01"].drop_duplicates("time").set_index("time").sort_index()
    o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    e_ = json.loads((ROOT / f"data/{sym.lower()}_econ.json").read_text())
    swl = e_["swap_long_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_long_points"] / e_["contract_size"]
    sws = e_["swap_short_points"] * e_["point"] if e_["swap_mode"] == 1 else e_["swap_short_points"] / e_["contract_size"]
    si, so = spread_model(sym, rel)
    dw = d.index.dayofweek.to_numpy()
    if sym in CRYPTO:
        w = np.ones(len(d))
    elif sym in IDX:
        w = np.where(dw == 4, 3.0, 1.0)
    else:
        w = np.where(dw == 2, 3.0, 1.0)
    return {"sym": sym, "t": d.index.to_numpy(), "o": o, "h": h, "l": l, "c": c, "atr": atr(o, h, l, c),
            "sp_in": si * o if rel else np.full(len(o), si), "sp_out": so * c if rel else np.full(len(o), so),
            "swl": swl, "sws": sws, "ref": c[-1], "rel": rel, "cw": np.r_[0, np.cumsum(w)]}


def outcomes(B, H, d, sx=1.0):
    """R and exit index for an entry at every bar's open, side d, held H bars (exit at close), 2 ATR stop."""
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]
    N = len(o)
    R = np.full(N, np.nan)
    XI = np.full(N, -1)
    A = np.r_[np.nan, B["atr"][:-1]]
    spi, spo = B["sp_in"] * sx, B["sp_out"] * sx
    i = np.arange(N - H + 1)
    i = i[np.isfinite(A[i]) & (A[i] > 0)]
    dist = 2.0 * A[i]
    px = o[i] + (spi[i] if d > 0 else 0.0)
    stop = px - d * dist
    ex = np.full(len(i), np.nan)
    xi = np.full(len(i), -1)
    done = np.zeros(len(i), bool)
    for k in range(H):
        j = i + k
        if d > 0:
            hit = ~done & (l[j] <= stop)
            fill = np.minimum(o[j], stop) if k > 0 else stop
        else:
            hit = ~done & (h[j] + spo[j] >= stop)
            fill = np.maximum(o[j] + spo[j], stop) if k > 0 else stop
        ex = np.where(hit, fill, ex)
        xi = np.where(hit, j, xi)
        done |= hit
    last = i + H - 1
    ex = np.where(done, ex, c[last] + (spo[last] if d < 0 else 0.0))
    xi = np.where(done, xi, last)
    nights = B["cw"][xi] - B["cw"][i]
    sw = (B["swl"] if d > 0 else B["sws"]) * (px / B["ref"] if B["rel"] else 1.0)
    R[i] = ((ex - px) * d + nights * sw) / dist
    XI[i] = xi
    return R, XI


def signals(A, L):
    c, at = A["c"], A["atr"]
    z = (c - np.r_[np.full(L, np.nan), c[:-L]]) / (at * np.sqrt(L))
    s = np.where(z > 1, 1, np.where(z < -1, -1, 0))
    return A["t"], s


def run_rule(sig_t, sig_s, B, OUT, H, mode):
    ok = sig_s != 0
    st, ss = sig_t[ok], sig_s[ok]
    bt = B["t"]
    idx = np.searchsorted(bt, st, side="right")
    good = idx < len(bt)
    st, ss, idx = st[good], ss[good], idx[good]
    good = (bt[idx] - st) <= np.timedelta64(4, "D")
    ss, idx = ss[good], idx[good]
    if not len(idx):
        return None
    # several signals onto the same entry bar: keep the latest
    keep = np.r_[idx[1:] != idx[:-1], True]
    ss, idx = ss[keep], idx[keep]
    dirs = ss * mode
    Rl, Xl, R2l, Rs, Xs, R2s = OUT[H]
    R = np.where(dirs > 0, Rl[idx], Rs[idx])
    R2 = np.where(dirs > 0, R2l[idx], R2s[idx])
    X = np.where(dirs > 0, Xl[idx], Xs[idx])
    v = np.isfinite(R)
    R, R2, X, idx, dirs = R[v], R2[v], X[v], idx[v], dirs[v]
    if H > 1:
        sel, lastx = [], -1
        for k in range(len(idx)):
            if idx[k] > lastx:
                sel.append(k)
                lastx = X[k]
        sel = np.array(sel, int)
        R, R2, idx, dirs = R[sel], R2[sel], idx[sel], dirs[sel]
    return pd.DataFrame({"entry": bt[idx], "R": R, "R2": R2, "d": dirs.astype(np.int8)})


def per_stats(T):
    out = {}
    for p, (a, z) in PER.items():
        S = T[(T.entry >= a) & (T.entry < z)]
        s = stats(S.R.to_numpy(float), S.entry.dt.normalize().to_numpy()) if len(S) else {"n": 0}
        out[p] = (s.get("n", 0), S.R.mean() if len(S) else np.nan, s.get("td", np.nan),
                  S.R2.mean() if len(S) else np.nan)
    return out


def money(S):
    s = stats(S.R.to_numpy(float), S.entry.dt.normalize().to_numpy())
    mo = S.groupby(S.entry.dt.to_period("M")).R.sum() * 10
    mo = mo.reindex(pd.period_range(mo.index.min(), mo.index.max(), freq="M"), fill_value=0)
    eq = mo.cumsum()
    yr = S.groupby(S.entry.dt.year).R.sum().round(1).to_dict()
    return (f"n {s['n']} ({s['n'] / len(mo):.1f}/mo) avg {s['avg']:+.3f}R t {s['td']:+.1f} | ${mo.mean():+.1f}/mo, worst "
            f"month ${mo.min():+.0f}, worst drop ${(eq - eq.cummax()).min():+.0f}, months up {100 * (mo > 0).mean():.0f}%"
            f" | longs {S[S.d > 0].R.mean():+.3f} shorts {S[S.d < 0].R.mean():+.3f} | R by year {yr}")


def fmt(ps):
    (bn, ba, bt, b2), (cn, ca, ct, _), (en, ea, et, _) = ps["build"], ps["check"], ps["exam"]
    return (f"build {bn:5d} {ba:+.3f}R t {bt:+.1f} (2x {b2:+.3f}) | check {cn:5d} {ca:+.3f}R t {ct:+.1f} | "
            f"exam {en:5d} {ea:+.3f}R t {et:+.1f}")


def main():
    M = {s: load(s) for s in MARKETS}
    print("loaded", flush=True)
    OUTS = {}
    for s, B in M.items():
        OUTS[s] = {}
        for H in HS:
            Rl, Xl = outcomes(B, H, 1)
            Rs, Xs = outcomes(B, H, -1)
            R2l, _ = outcomes(B, H, 1, 2.0)
            R2s, _ = outcomes(B, H, -1, 2.0)
            OUTS[s][H] = (Rl, Xl, R2l, Rs, Xs, R2s)
    SIG = {(s, L): signals(M[s], L) for s in MARKETS for L in LS}
    print("outcomes ready", flush=True)
    parts = []
    for a in MARKETS:
        for b in MARKETS:
            for L in LS:
                st, ss = SIG[(a, L)]
                for H in HS:
                    for mname, mode in MODES:
                        T = run_rule(st, ss, M[b], OUTS[b], H, mode)
                        if T is None:
                            continue
                        T["A"], T["B"], T["L"], T["H"], T["mode"] = a, b, L, H, mname
                        parts.append(T)
        print("done", a, flush=True)
    T = pd.concat(parts, ignore_index=True)
    T = T[T.entry >= "2011-01-01"]
    for col in ("A", "B", "mode"):
        T[col] = T[col].astype("category")
    T.to_pickle(ROOT / "data/adaptive/leadlag_trades.pkl")
    X = T[T.A != T.B]
    C = T[T.A == T.B]
    L_ = [f"{len(X)} trades over {X.groupby(['A', 'B', 'L', 'H', 'mode'], observed=True).ngroups} lead-lag rules "
          f"(+ {len(C)} trades in the A = B control)", ""]

    L_.append("== per rule: BUILD >= 60 trades, t >= 3, double spread > 0 -> CHECK > 0, t >= 1.5 -> EXAM > 0")
    nb, passed = 0, []
    for key, G in X.groupby(["A", "B", "L", "H", "mode"], observed=True):
        ps = per_stats(G)
        bn, ba, bt, b2 = ps["build"]
        if not (bn >= 60 and np.isfinite(bt) and bt >= 3 and b2 > 0):
            continue
        nb += 1
        _, ca, ct, _ = ps["check"]
        _, ea, _, _ = ps["exam"]
        okc = np.isfinite(ca) and ca > 0 and np.isfinite(ct) and ct >= 1.5
        oke = okc and np.isfinite(ea) and ea > 0
        flag = "PASS" if oke else ("check ok, exam FAIL" if okc else "check FAIL")
        a, b, L, H, m = key
        L_.append(f"   {a:10s}-> {b:10s} L{L} H{H} {m:6s} {fmt(ps)}  {flag}")
        if oke:
            passed.append(key)
    L_.append(f"   build survivors: {nb}; full passes: {len(passed)}")

    L_.append("")
    L_.append("== families pooled over all pairs: BUILD t >= 3 -> CHECK t >= 2 -> EXAM > 0")
    fam_pass = []
    for key, G in X.groupby(["L", "H", "mode"], observed=True):
        ps = per_stats(G)
        ok = ps["build"][2] >= 3 and ps["check"][2] >= 2 and ps["check"][1] > 0 and ps["exam"][1] > 0
        L_.append(f"   L{key[0]} H{key[1]} {key[2]:6s} {fmt(ps)}{'  FAMILY PASS' if ok else ''}")
        if ok:
            fam_pass.append(("all",) + key)
    L_.append("")
    L_.append("== families by group pair (A group -> B group)")
    X = X.assign(gp=X.A.astype(str).map(GROUP) + "->" + X.B.astype(str).map(GROUP))
    for key, G in X.groupby(["gp", "L", "H", "mode"], observed=True):
        ps = per_stats(G)
        ok = ps["build"][2] >= 3 and ps["check"][2] >= 2 and ps["check"][1] > 0 and ps["exam"][1] > 0
        L_.append(f"   {key[0]:8s} L{key[1]} H{key[2]} {key[3]:6s} {fmt(ps)}{'  FAMILY PASS' if ok else ''}")
        if ok:
            fam_pass.append(key)
    L_.append("")
    L_.append("== control: a market's own move (A = B), pooled")
    for key, G in C.groupby(["L", "H", "mode"], observed=True):
        L_.append(f"   L{key[0]} H{key[1]} {key[2]:6s} {fmt(per_stats(G))}")
    if passed or fam_pass:
        L_.append("")
        L_.append("== money view of passes ($10 risk a trade, 2011-2026)")
        for a, b, L, H, m in passed:
            S = X[(X.A == a) & (X.B == b) & (X.L == L) & (X.H == H) & (X["mode"] == m)]
            Cc = C[(C.B == b) & (C.L == L) & (C.H == H) & (C["mode"] == m)]
            L_.append(f"   {a} -> {b} L{L} H{H} {m}: {money(S)}")
            L_.append(f"      control {b} own move: {fmt(per_stats(Cc))}")
        for key in fam_pass:
            if key[0] == "all":
                S = X[(X.L == key[1]) & (X.H == key[2]) & (X["mode"] == key[3])]
            else:
                S = X[(X.gp == key[0]) & (X.L == key[1]) & (X.H == key[2]) & (X["mode"] == key[3])]
            L_.append(f"   family {key}: {money(S)}")
    txt = "\n".join(L_)
    print(txt)
    (ROOT / "results/leadlag.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
