"""News study round 2 (2026-11-22): the 9 deeper direction ideas of results/NEWS_PLAN_2.md (approved by the
user before any run). Events: data/news_events.csv (2016+, clock verified). FOMC statements:
data/fomc_statements/*.htm (federalreserve.gov). Search years 2016-2024; 2025-2026 is held back for a
one-try final exam of whatever passes.

Fixed choices (written before results):
  release bar  H1 bar holding the release (08:00 for NFP/CPI, 14:00 for FOMC); reaction r1 = its close -
               open in daily-ATR units (previous days' ATR from H1 bars by NY date). Entry = next bar's open.
  exits        +1h, +4h (capped at 16:00 for the intraday ones), 16:00, next day 16:00, +3 / +5 trading
               days 16:00. Real spread on entry and exit, swaps for nights held.
  1 SIZE       |r1| quintiles (cut points from 2016-2024 per event type); follow vs fade.
  2 AGREE      USD direction of the first hour on 8 USD markets (EUR, GBP, AUD, NZD, GOLD inverted;
               JPY, CHF, CAD direct). Full agreement (8/8) -> trade every market in that USD direction
               (stocks/BTC: their own first-hour direction, only on full-agreement events).
  3 TREND      follow only when r1 points with the daily trend (prior close above/below both SMA50 and
               SMA200, by NY date).
  4 DRIFT      follow / fade held 1, 3, 5 days (all events and the top size quintile).
  5 PRESSER    M15 (2022+): FOMC 14:00-14:30 direction; fade / follow from 14:30 to 16:00.
  6 STRADDLE   M15 (2022+): buy-stop / sell-stop at the 08:30 (14:00) bar open +- k x daily ATR
               (k = 0.15, 0.30); fill = level + 3x spread; both levels touched in the first bar = a
               full loss; stop = the other level, target 2R, flat 16:00.
  7 FED WORDS  rate change vs the previous statement (hike/cut/hold) and the change in a fixed hawkish
               minus dovish phrase score; USD up if hike, else if the score rose. Trade at 15:00 (H1) -> 16:00
               and next day 16:00; stocks/gold/BTC opposite to the dollar.
  8 SQUEEZE    3-day range before the event / 20-day average daily range: lowest third vs highest third,
               combined with follow.
  9 ML         logistic regression, walk-forward by year (train on all earlier years, test 2018..2024),
               features: event type, r1, |r1|, agreement, trend alignment, squeeze, asset class; trade the
               predicted side when probability > 0.55, exit 16:00.
Pass: t >= 3 pooled, > half of markets positive, both halves of 2016-2024 positive -> final exam 2025-26.

  python tools/news_study2.py        -> results/news/summary2.txt
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402
from tools.news_study import EV, Mkt, tstat   # noqa: E402

OUT = ROOT / "results/news"
EXAM = pd.Timestamp("2025-01-01")
USD_SIGN = {"EURUSD": -1, "GBPUSD": -1, "AUDUSD": -1, "NZDUSD": -1, "GOLD": -1, "USDJPY": 1, "USDCHF": 1, "USDCAD": 1}
RISK_ON = {"US500Cash": -1, "US100Cash": -1, "BTCUSD": -1}      # hawkish dollar-up -> stocks/BTC down
LINES: list[str] = []
HAWK = ["inflation remains elevated", "elevated", "strong", "solid", "robust", "tighten", "firming", "raise",
        "increase in the target range", "additional policy firming", "upside risk", "ongoing increases",
        "reduce its holdings", "reducing its holdings", "further increases"]
DOVE = ["lower", "decrease", "cut", "accommodative", "patient", "weak", "soft", "moderate", "slowed",
        "downside risk", "eased", "uncertainty", "appropriate to maintain", "support", "low"]


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


# ------------------------------------------------------------------ trading helper with swaps
def trade(M, i_in, i_out, d, spread_mult=1.0, stop=None, target=None):
    B = M.B
    o, h, l, sp = B["o"], B["h"], B["l"], B["sp"] * spread_mult
    ent = o[i_in] + (sp[i_in] if d > 0 else 0.0)
    px, k_end = None, i_out
    for k in range(i_in, i_out):
        lo, hi = (l[k], h[k]) if d > 0 else (l[k] + sp[k], h[k] + sp[k])
        if stop is not None and ((d > 0 and lo <= stop) or (d < 0 and hi >= stop)):
            op = o[k] + (0 if d > 0 else sp[k])
            px = stop if k == i_in else (min(stop, op) if d > 0 else max(stop, op))
            k_end = k
            break
        if target is not None and k > i_in and ((d > 0 and hi >= target) or (d < 0 and lo <= target)):
            px, k_end = target, k
            break
    if px is None:
        px = o[i_out] + (0.0 if d > 0 else sp[i_out])
    C = B["C"]
    nights = int(B["dayi"][k_end] - B["dayi"][i_in])
    sw = (C["swl"] if d > 0 else C["sws"]) * (ent / C["swref"] if C["swref"] > 0 else 1.0) * nights
    return (px - ent) * d + sw


# ------------------------------------------------------------------ Fed statements
def fed_scores():
    rows = []
    for f in sorted((ROOT / "data/fomc_statements").glob("*.htm")):
        html = f.read_text(encoding="utf-8", errors="ignore")
        txt = re.sub(r"<[^>]+>", " ", html)
        txt = re.sub(r"\s+", " ", txt).lower().replace("‑", "-").replace("–", "-").replace("&nbsp;", " ")
        a = txt.find("for release at")
        ends = [txt.find(k, a + 1) for k in ("voting for", "voting in favor", "voting against", "implementation note",
                                             "for media inquiries", "last update")]
        b = min([e for e in ends if e > a] or [-1])
        body = txt[a + 40:b] if 0 <= a < b else txt                # statement text only
        m = re.search(r"target range for the federal funds rate[^.]*?(\d[\d\-/\.]*) to (\d[\d\-/\.]*) percent", body)
        up = np.nan
        if m:
            parts = m.group(2).strip(".").split("-")
            up = sum(float(eval(p)) for p in parts if p)           # "4-3/4" -> 4.75, "5" -> 5
        words = max(len(body.split()), 1)
        hk = sum(body.count(w) for w in HAWK)
        dv = sum(body.count(w) for w in DOVE)
        rows.append((pd.Timestamp(f.stem), up, 1000 * (hk - dv) / words, words))
    df = pd.DataFrame(rows, columns=["date", "upper", "score", "words"]).sort_values("date")
    df["dr"] = np.sign(df.upper.diff().round(3))
    df["ds"] = df.score.diff()
    df["usd"] = np.where(df.dr != 0, df.dr, np.sign(df.ds))
    return df.set_index("date")


# ------------------------------------------------------------------ event table (H1)
def build_events():
    Ms = {m: Mkt(m, "h1") for m in E.MARKETS}
    rel = {"NFP": 800, "CPI": 800, "FOMC": 1400}
    rows = []
    for m, M in Ms.items():
        B = M.B
        days = np.array(M.days)
        dd = pd.DataFrame({"h": B["h"], "l": B["l"], "c": B["c"]}, index=pd.DatetimeIndex(B["t"]))
        D = dd.groupby(dd.index.normalize()).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        D = D[D.index.weekday < 5] if m != "BTCUSD" else D
        s50, s200 = D.c.rolling(50).mean().shift(1), D.c.rolling(200).mean().shift(1)
        pcl = D.c.shift(1)
        trend = np.where((pcl > s50) & (pcl > s200), 1, np.where((pcl < s50) & (pcl < s200), -1, 0))
        trend = pd.Series(trend, index=D.index)
        rng3 = (D.h.rolling(3).max() - D.l.rolling(3).min()).shift(1)
        avg20 = (D.h - D.l).rolling(20).mean().shift(4)
        squeeze = rng3 / (3 * avg20)
        for _, x in EV.iterrows():
            day, ev = x.date, x.event
            ir = M.idx(day, rel[ev])
            a = M.datr.get(day, np.nan)
            i16 = M.idx(day, 1600)
            if ir is None or i16 is None or not np.isfinite(a) or ir + 2 >= B["n"]:
                continue
            j = np.searchsorted(days, day)
            fut = {}
            for k in (1, 3, 5):
                fut[k] = M.idx(days[j + k], 1600) if j + k < len(days) else None
            rows.append(dict(m=m, day=day, ev=ev, ir=ir, i16=i16, a=a, r1=(B["c"][ir] - B["o"][ir]) / a,
                             trend=trend.get(day, 0), sq=squeeze.get(day, np.nan), f1=fut[1], f3=fut[3], f5=fut[5]))
    T = pd.DataFrame(rows)
    # agreement: USD direction on the 8 USD markets
    usd = T[T.m.isin(USD_SIGN)].assign(u=lambda d: np.sign(d.r1) * d.m.map(USD_SIGN))
    ag = usd.groupby(["day", "ev"]).u.agg(["sum", "count"])
    T = T.merge(ag.rename(columns={"sum": "usd_sum", "count": "usd_n"}), left_on=["day", "ev"], right_index=True, how="left")
    return T, Ms


def evaluate(name, recs):
    """recs: list of (market, day, pnl_in_ATR). Prints search-window stats, returns dict."""
    df = pd.DataFrame(recs, columns=["m", "day", "r"]).dropna()
    S = df[df.day < EXAM]
    n, mu, t = tstat(S.r)
    if n < 20:
        return None
    mp = S.groupby("m").r.mean()
    h = S.sort_values("day").r.to_numpy()
    h1, h2 = h[:len(h) // 2].mean(), h[len(h) // 2:].mean()
    ok = t >= 3 and (mp > 0).mean() > 0.5 and h1 > 0 and h2 > 0
    X = df[df.day >= EXAM]
    res = dict(name=name, n=n, avg=mu, t=t, mk=f"{int((mp > 0).sum())}/{len(mp)}", h1=h1, h2=h2, ok=ok,
               exam_n=len(X), exam_avg=X.r.mean() if len(X) else np.nan,
               exam_t=tstat(X.r)[2] if len(X) >= 3 else np.nan)
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    T, Ms = build_events()
    say(f"Event table: {len(T)} event x market rows, {T.day.nunique()} event days (2016-01 -> 2026-11)")
    R = []

    def run(name, sel, side, exit_key, spread=1.0):
        recs = []
        for _, x in sel.iterrows():
            M = Ms[x.m]
            d = int(side(x))
            if d == 0:
                continue
            i_in = x.ir + 1
            if exit_key == "1h":
                i_out = min(i_in + 1, x.i16)
            elif exit_key == "4h":
                i_out = min(i_in + 4, x.i16)
            elif exit_key == "16":
                i_out = x.i16
            else:
                i_out = x[exit_key]
            if i_out is None or (isinstance(i_out, float) and not np.isfinite(i_out)) or int(i_out) <= i_in:
                continue
            recs.append((x.m, x.day, trade(M, i_in, int(i_out), d, spread) / x.a))
        r = evaluate(name, recs)
        if r:
            R.append(r)

    fol = lambda x: np.sign(x.r1)
    fad = lambda x: -np.sign(x.r1)
    # 1 SIZE quintiles
    for ev in ("NFP", "CPI", "FOMC"):
        Te = T[T.ev == ev]
        cuts = np.nanquantile(Te[Te.day < EXAM].r1.abs(), [0.2, 0.4, 0.6, 0.8])
        q = np.searchsorted(cuts, Te.r1.abs())
        for qi in range(5):
            sel = Te[q == qi]
            for ex in ("1h", "4h", "16", "f1"):
                run(f"1 SIZE {ev} quintile {qi + 1} follow exit {ex}", sel, fol, ex)
                run(f"1 SIZE {ev} quintile {qi + 1} fade exit {ex}", sel, fad, ex)
    # 2 AGREE
    full = T[T.usd_n.ge(7) & (T.usd_sum.abs() >= T.usd_n)]
    for ev in ("NFP", "CPI", "FOMC", "ALL"):
        sel = full if ev == "ALL" else full[full.ev == ev]
        usd_side = lambda x: (np.sign(x.usd_sum) * USD_SIGN[x.m]) if x.m in USD_SIGN else np.sign(x.r1)
        for ex in ("4h", "16", "f1", "f3"):
            run(f"2 AGREE {ev} full agreement follow exit {ex}", sel, usd_side, ex)
            run(f"2 AGREE {ev} full agreement fade exit {ex}", sel, lambda x: -usd_side(x), ex)
    # 3 TREND
    for ev in ("NFP", "CPI", "FOMC", "ALL"):
        Te = T if ev == "ALL" else T[T.ev == ev]
        sel = Te[np.sign(Te.r1) == Te.trend]
        for ex in ("4h", "16", "f1", "f3", "f5"):
            run(f"3 TREND {ev} spike with trend, follow exit {ex}", sel, fol, ex)
        sel = Te[(np.sign(Te.r1) == -Te.trend) & (Te.trend != 0)]
        for ex in ("16", "f1", "f3"):
            run(f"3 TREND {ev} spike against trend, fade exit {ex}", sel, fad, ex)
    # 4 DRIFT
    for ev in ("NFP", "CPI", "FOMC"):
        Te = T[T.ev == ev]
        for ex in ("f1", "f3", "f5"):
            run(f"4 DRIFT {ev} follow hold {ex}", Te, fol, ex)
            run(f"4 DRIFT {ev} fade hold {ex}", Te, fad, ex)
    # 8 SQUEEZE
    for ev in ("NFP", "CPI", "FOMC"):
        Te = T[T.ev == ev]
        lo_c, hi_c = np.nanquantile(Te[Te.day < EXAM].sq, [1 / 3, 2 / 3])
        for lab, sel in (("quiet before", Te[Te.sq <= lo_c]), ("busy before", Te[Te.sq >= hi_c])):
            for ex in ("16", "f1"):
                run(f"8 SQUEEZE {ev} {lab}, follow exit {ex}", sel, fol, ex)
                run(f"8 SQUEEZE {ev} {lab}, fade exit {ex}", sel, fad, ex)
    # 7 FED WORDS
    F = fed_scores()
    say(f"Fed statements parsed: {F.upper.notna().sum()}/{len(F)} with a rate range; hikes {int((F.dr > 0).sum())},"
        f" cuts {int((F.dr < 0).sum())}, holds {int((F.dr == 0).sum())}")
    Tf = T[T.ev == "FOMC"].merge(F[["usd", "dr", "ds"]], left_on="day", right_index=True, how="left")
    for lab, sel in (("all meetings", Tf), ("hold meetings (wording only)", Tf[Tf.dr == 0])):
        side = lambda x: x.usd * (USD_SIGN.get(x.m, 0) or RISK_ON.get(x.m, 0))
        for ex in ("16", "f1", "f3"):
            run(f"7 FED WORDS {lab}, trade 15:00 exit {ex}", sel, side, ex)
    # 5 PRESSER and 6 STRADDLE on M15
    pres, strad = {}, {}
    for m in E.MARKETS:
        M = Mkt(m, "m15")
        if not M.ok:
            continue
        B = M.B
        for _, x in EV.iterrows():
            day, ev = x.date, x.event
            a = M.datr.get(day, np.nan)
            i16 = M.idx(day, 1600)
            if not np.isfinite(a) or i16 is None:
                continue
            if ev == "FOMC":
                i0, i2 = M.idx(day, 1400), M.idx(day, 1430)
                if i0 is not None and i2 is not None and i2 < i16:
                    d1 = int(np.sign(B["o"][i2] - B["o"][i0]))
                    if d1:
                        for lab, d in (("fade", -d1), ("follow", d1)):
                            pres.setdefault(f"5 PRESSER FOMC 14:00-14:30 move, {lab} 14:30 -> 16:00", []).append(
                                (m, day, trade(M, i2, i16, d) / a))
            ir = M.idx(day, 830 if ev != "FOMC" else 1400)
            if ir is None or ir + 1 >= i16:
                continue
            P = B["o"][ir]
            for kk in (0.15, 0.30):
                up, dn = P + kk * a, P - kk * a
                hit_u, hit_d = B["h"][ir] + B["sp"][ir] >= up, B["l"][ir] <= dn
                key = f"6 STRADDLE {ev} +-{kk} ATR, 3x spread, stop other side, 2R"
                if hit_u and hit_d:
                    strad.setdefault(key, []).append((m, day, -(up - dn) / a - 3 * B["sp"][ir] / a))
                    continue
                if not (hit_u or hit_d):
                    continue
                d = 1 if hit_u else -1
                fill = (up + 3 * B["sp"][ir]) if d > 0 else (dn - 3 * B["sp"][ir])
                stop = dn if d > 0 else up
                risk = abs(fill - stop)
                tgt = fill + d * 2 * risk
                pnl = np.nan
                for k in range(ir + 1, i16 + 1):
                    lo, hi = (B["l"][k], B["h"][k]) if d > 0 else (B["l"][k] + B["sp"][k], B["h"][k] + B["sp"][k])
                    if (d > 0 and lo <= stop) or (d < 0 and hi >= stop):
                        pnl = -risk
                        break
                    if (d > 0 and hi >= tgt) or (d < 0 and lo <= tgt):
                        pnl = 2 * risk
                        break
                if not np.isfinite(pnl):
                    pnl = (B["o"][i16] + (0 if d > 0 else B["sp"][i16]) - fill) * d
                strad.setdefault(key, []).append((m, day, pnl / a))
    for name, recs in list(pres.items()) + list(strad.items()):
        r = evaluate(name, recs)
        if r:
            R.append(r)
    # 9 ML walk-forward
    from sklearn.linear_model import LogisticRegression
    X = T.copy()
    X["y_ret"] = np.nan
    for i, x in X.iterrows():
        M = Ms[x.m]
        if x.i16 > x.ir + 1:
            X.at[i, "y_ret"] = trade(M, x.ir + 1, x.i16, 1) / x.a      # long return to 16:00 (costs incl.)
    X = X.dropna(subset=["y_ret", "sq"])
    X["agree"] = np.where(X.m.isin(USD_SIGN), X.usd_sum * X.m.map(USD_SIGN).fillna(0) / X.usd_n.clip(lower=1), 0)
    X["tal"] = X.trend * np.sign(X.r1)
    feats = ["r1", "absr1", "agree", "tal", "sq", "nfp", "cpi", "fx", "idx"]
    X["absr1"] = X.r1.abs()
    X["nfp"], X["cpi"] = (X.ev == "NFP").astype(int), (X.ev == "CPI").astype(int)
    X["fx"] = X.m.isin(["EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD"]).astype(int)
    X["idx"] = X.m.isin(["US500Cash", "US100Cash"]).astype(int)
    X["yr"] = X.day.dt.year
    recs = []
    for yr in range(2018, 2027):
        tr, te = X[X.yr < yr], X[X.yr == yr]
        if len(te) == 0:
            continue
        clf = LogisticRegression(C=0.5, max_iter=500).fit(tr[feats], (tr.y_ret > 0).astype(int))
        p = clf.predict_proba(te[feats])[:, 1]
        for (_, x), pi in zip(te.iterrows(), p):
            if pi > 0.55 or pi < 0.45:
                d = 1 if pi > 0.55 else -1
                recs.append((x.m, x.day, trade(Ms[x.m], x.ir + 1, x.i16, d) / x.a))
    r = evaluate("9 ML logistic walk-forward (2018-2024 test years), exit 16:00", recs)
    if r:
        R.append(r)
    P = pd.DataFrame(R)
    say(f"\n{len(P)} variants tested on 2016-2024 (search years). PASS = t >= 3, > half the markets positive,"
        f" both halves positive.")
    say(f"Passing: {int(P.ok.sum())}. Positive average: {int((P.avg > 0).sum())} of {len(P)}.\n")
    show = P.sort_values("t", ascending=False)
    pd.set_option("display.width", 250)
    say("Top 25 by luck score (exam = 2025-2026, never used in the search):")
    say(show.head(25)[["name", "n", "avg", "t", "mk", "h1", "h2", "ok", "exam_n", "exam_avg", "exam_t"]].round(3).to_string(index=False))
    say("\nPer idea, best variant:")
    P["idea"] = P.name.str.split(" ").str[0]
    for idea, g in P.groupby("idea"):
        b = g.sort_values("t").iloc[-1]
        say(f"   idea {idea}: {len(g):3d} variants, best t {b.t:+.1f} avg {b.avg:+.3f} ({b['name']})")
    P.to_csv(OUT / "variants2.csv", index=False)
    (OUT / "summary2.txt").write_text("\n".join(LINES), encoding="utf-8")


if __name__ == "__main__":
    main()
