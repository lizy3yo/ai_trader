"""News study (2026-11-22): NFP / CPI / FOMC moves on the standard universe, 2016-2026.
Plan: results/NEWS_PROTOCOL.md (written before the run). Dates: data/news_events.csv (BLS + Federal Reserve).

  python tools/news_study.py          -> results/news/summary.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.video_r21_test as E          # noqa: E402

OUT = ROOT / "results/news"
START = pd.Timestamp("2016-01-01")
EV = pd.read_csv(ROOT / "data/news_events.csv", parse_dates=["date"])
EV = EV[(EV.date >= START) & (EV.date <= pd.Timestamp("2026-11-21")) & EV.time_et.isin(["08:30", "14:00"])]
LINES: list[str] = []


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


def tstat(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return len(x), np.nan, np.nan
    return len(x), x.mean(), x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))


class Mkt:
    def __init__(self, m, tf):
        B = E.load(m, tf)
        self.ok = B is not None
        if not self.ok:
            return
        self.B = B
        t = pd.DatetimeIndex(B["t"])
        keep = t >= START - pd.Timedelta(days=40)
        self.t = t
        self.key = pd.Series(np.arange(B["n"]), index=pd.MultiIndex.from_arrays([t.normalize(), t.hour * 100 + t.minute]))
        self.key = self.key[~self.key.index.duplicated()]
        H = B if tf == "h1" else E.load(m, "h1")                # daily range built from H1 bars on NY dates
        hh = pd.DataFrame({"h": H["h"], "l": H["l"], "c": H["c"]}, index=pd.DatetimeIndex(H["t"]))
        dd = hh.groupby(hh.index.normalize()).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        dd = dd[dd.index.weekday < 5] if m != "BTCUSD" else dd
        pc = dd.c.shift(1)
        tr = np.maximum(dd.h - dd.l, np.maximum((dd.h - pc).abs(), (dd.l - pc).abs()))
        self.datr = tr.rolling(14).mean().shift(1)               # previous days' ATR (known in advance)
        self.days = sorted(set(t[keep].normalize()))

    def idx(self, day, hm):
        try:
            return int(self.key.loc[(day, hm)])
        except KeyError:
            return None

    def trade(self, i_in, i_out, d, spread_mult=1.0, stop=None):
        """Enter at bar i_in's open, exit at bar i_out's open (or the stop). Returns P&L in price units."""
        B = self.B
        o, sp = B["o"], B["sp"] * spread_mult
        ent = o[i_in] + (sp[i_in] if d > 0 else 0.0)
        ex_px = None
        if stop is not None:
            for k in range(i_in, i_out):
                lo, hi = (B["l"][k], B["h"][k]) if d > 0 else (B["l"][k] + sp[k], B["h"][k] + sp[k])
                if (d > 0 and lo <= stop) or (d < 0 and hi >= stop):
                    op = o[k] + (0 if d > 0 else sp[k])
                    ex_px = stop if k == i_in else (min(stop, op) if d > 0 else max(stop, op))
                    break
        if ex_px is None:
            ex_px = o[i_out] + (0.0 if d > 0 else sp[i_out])
        return (ex_px - ent) * d


def prev_day(days, d):
    j = np.searchsorted(days, d) - 1
    return days[j] if j >= 0 else None


def size_test():
    say("== 1. SIZE (H1, 2016-2026): release-hour range and whole-day range vs normal, in daily-ATR units")
    for m in E.MARKETS:
        M = Mkt(m, "h1")
        B = M.B
        rng = pd.Series(B["h"] - B["l"], index=M.t)
        row = []
        for ev, hm in (("NFP", 800), ("CPI", 800), ("FOMC", 1400)):
            dd = set(EV[EV.event == ev].date)
            sel = rng[(M.t.hour * 100 == hm) & (M.t >= START)]
            dn = sel.index.normalize()
            is_ev = dn.isin(dd)
            a = M.datr.reindex(dn).to_numpy()
            r = sel.to_numpy() / a
            row.append(f"{ev} hour {np.nanmean(r[is_ev]):.2f} vs {np.nanmean(r[~is_ev]):.2f} ({np.nanmean(r[is_ev]) / np.nanmean(r[~is_ev]):.1f}x)")
        say(f"   {m:10s} " + " | ".join(row))
    # weekly
    say("   Weekly (D1): average absolute weekly move, weeks with NFP+CPI+FOMC news vs weeks with none")
    for m in ("US500Cash", "US100Cash", "GOLD", "EURUSD", "USDJPY", "BTCUSD"):
        D = E.load(m, "d1")
        c = pd.Series(D["c"], index=pd.DatetimeIndex(D["t"]))
        c = c[c.index >= START]
        wk = c.resample("W-FRI").last().pct_change().abs() * 100
        evw = EV.date.dt.to_period("W-FRI").value_counts()
        k = wk.index.to_period("W-FRI").map(lambda p: evw.get(p, 0))
        say(f"   {m:10s} weeks with 2+ events {wk[k >= 2].mean():.2f}% | 1 event {wk[k == 1].mean():.2f}% | none {wk[k == 0].mean():.2f}%")
    say()


def pre_drift():
    say("== 2. PRE-EVENT DRIFT (H1): buy 16:00 the day before, sell at the bar before the release; vs all other days")
    for ev, hm_exit in (("FOMC", 1400), ("NFP", 800), ("CPI", 800)):
        dd = set(EV[EV.event == ev].date)
        say(f"  -- {ev}")
        pooled_ev, pooled_base = [], []
        for m in E.MARKETS:
            M = Mkt(m, "h1")
            evr, base = [], []
            for day in M.days:
                if day < START or day.weekday() >= 5:
                    continue
                pd_ = prev_day(M.days, day)
                if pd_ is None:
                    continue
                i0, i1 = M.idx(pd_, 1600), M.idx(day, hm_exit)
                a = M.datr.get(day, np.nan)
                if i0 is None or i1 is None or not np.isfinite(a) or i1 <= i0:
                    continue
                r = M.trade(i0, i1, 1) / a
                (evr if day in dd else base).append(r)
            n, mu, t = tstat(evr)
            nb, mb, tb = tstat(base)
            pooled_ev += evr
            pooled_base += base
            say(f"     {m:10s} event days {n:4d}  avg {mu:+.3f} ATR (t {t:+.1f}) | other days avg {mb:+.3f} (t {tb:+.1f})")
        n, mu, t = tstat(pooled_ev)
        say(f"     ALL        event days {n:4d}  avg {mu:+.3f} ATR (t {t:+.1f}) | other days {tstat(pooled_base)[1]:+.3f}")
    say()


def post_move(tf):
    """3 follow / 4 fade / 5 breakout (M15 only)."""
    say(f"== 3-5. AFTER THE RELEASE ({tf.upper()}): follow / fade the release bar, in daily-ATR units after costs")
    rel = {"h1": {"NFP": 800, "CPI": 800, "FOMC": 1400}, "m15": {"NFP": 830, "CPI": 830, "FOMC": 1400}}[tf]
    res = {}
    for m in E.MARKETS:
        M = Mkt(m, tf)
        if not M.ok:
            continue
        B = M.B
        for ev in ("NFP", "CPI", "FOMC"):
            for _, x in EV[EV.event == ev].iterrows():
                day = x.date
                ir = M.idx(day, rel[ev])
                if ir is None or ir + 2 >= B["n"]:
                    continue
                a = M.datr.get(day, np.nan)
                i16 = M.idx(day, 1600)
                if not np.isfinite(a) or i16 is None or i16 <= ir + 1:
                    continue
                d = int(np.sign(B["c"][ir] - B["o"][ir]))
                if d == 0:
                    continue
                i_in = ir + 1
                i1h = min(i_in + (1 if tf == "h1" else 4), i16)
                stop_f = B["l"][ir] if d > 0 else B["h"][ir]
                rows = {
                    "3A follow, stop other end of release bar, exit 16:00": M.trade(i_in, i16, d, stop=stop_f),
                    "3B follow, no stop, exit 16:00": M.trade(i_in, i16, d),
                    "3C follow, exit 16:00, 2x spread": M.trade(i_in, i16, d, 2.0),
                    "4A fade, exit after 1 hour": M.trade(i_in, i1h, -d),
                    "4B fade, exit 16:00": M.trade(i_in, i16, -d),
                }
                if tf == "m15":                                            # 5: 30-minute range breakout
                    hi, lo = B["h"][ir:ir + 2].max(), B["l"][ir:ir + 2].min()
                    r5 = np.nan
                    for k in range(ir + 2, i16):
                        up, dn = B["h"][k] + B["sp"][k] > hi, B["l"][k] < lo
                        if up or dn:
                            dd_ = 1 if up and not dn else (-1 if dn and not up else 0)
                            if dd_ and k + 1 < i16:
                                r5 = M.trade(k + 1, i16, dd_, stop=lo if dd_ > 0 else hi)
                            break
                    rows["5 30-min range breakout, stop other side, exit 16:00"] = r5
                for k_, v in rows.items():
                    res.setdefault((ev, k_), []).append((m, day, v / a))
    for (ev, k_), v in sorted(res.items()):
        df = pd.DataFrame(v, columns=["m", "day", "r"]).dropna()
        n, mu, t = tstat(df.r)
        mp = df.groupby("m").r.mean()
        h = df.sort_values("day").r.to_numpy()
        say(f"   {ev:4s} {k_:54s} n {n:4d} avg {mu:+.3f} ATR t {t:+5.1f} | markets + {int((mp > 0).sum())}/{len(mp)}"
            f" | halves {h[:len(h) // 2].mean():+.3f} {h[len(h) // 2:].mean():+.3f}")
    say()


def bot_filter():
    say("== 6. NEWS FILTER FOR THE PROVEN BOTS (whole-history replay, trades closed 2016+)")
    from bot.backtest import load_csv_bars, load_econ, run_backtest
    from tools.factory import _base
    from tools.research import apply_params
    from tools.trade_extremes import LEGS
    evd = set(EV.date)
    for key in ("sp500", "gold"):
        mk, strat, tf, p, start = LEGS[key]
        cfg = apply_params(_base(mk), strat, tf, p)
        bars = load_csv_bars(f"data/{mk.lower()}_{tf.lower()}.csv")
        if start:
            bars = bars[bars.index >= start]
        tl = pd.DataFrame(run_backtest(cfg, bars, load_econ(mk), verbose=False).trade_log)
        tl["R"] = tl.pnl / tl.risk_amount
        tl["o"] = pd.to_datetime(tl.open_time).dt.normalize()
        tl["c"] = pd.to_datetime(tl.close_time).dt.normalize()
        tl = tl[tl.c >= START]
        held = tl.apply(lambda r: any(d in evd for d in pd.date_range(r.o, r.c)), axis=1)
        opened = tl.o.isin(evd) | (tl.o + pd.Timedelta(days=1)).isin(evd)
        for lab, msk in (("held over a news day", held), ("opened on / the day before news", opened)):
            a, b = tl.R[msk], tl.R[~msk]
            tdiff = (b.mean() - a.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
            say(f"   {key:6s} {lab:32s}: {len(a):4d} trades avg {a.mean():+.3f}R | other {len(b):4d} trades avg {b.mean():+.3f}R"
                f" | difference t {tdiff:+.1f} | total if skipped: {b.sum():+.1f}R vs all {tl.R.sum():+.1f}R")
    say()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    size_test()
    pre_drift()
    post_move("h1")
    post_move("m15")
    bot_filter()
    (OUT / "summary.txt").write_text("\n".join(LINES), encoding="utf-8")


if __name__ == "__main__":
    main()
