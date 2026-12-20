"""Round 91: GFT (Goat Funded Trader) challenges replayed on our bots' backtest trades.

    python tools/round91.py      -> results/round91/results.txt   (plan: results/ROUND91_PLAN.md)
"""
from __future__ import annotations

import heapq
import os
import pickle
import sqlite3
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/round91"
NS = 1_000_000_000
DAY = 86400 * NS
H7 = 7 * 3600 * NS
L = []


def say(s=""):
    L.append(s)
    print(s, flush=True)


def to_ny(ts):
    t = pd.DatetimeIndex(pd.to_datetime(ts))
    n = t.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT").tz_convert("America/New_York").tz_localize(None)
    return pd.DatetimeIndex(np.where(n.isna(), t - pd.Timedelta(hours=7), n))


# ------------------------------------------------------------------ trades: (open ns NY, close ns NY, name, sym, dir, R, notional per $1 risk, class)
def gold_bot():
    V = pickle.load(open(ROOT / "results/round90/trades.pkl", "rb"))["bot"]
    out = []
    for r in V.itertuples():
        out.append((pd.Timestamp(r.T).value, pd.Timestamp(r.TX).value, "Gold bot", "GOLD", int(r.d),
                    float(r.R) - 0.07 / float(r.risk), float(r.px) / float(r.risk), "metal"))
    return out


DBS = {"Gold trend": ("trades", "GOLD", "metal"), "S&P 500 dip-buyer": ("trades_us500_rsi2", "US500", "index"),
       "Japan 225 pullback": ("trades_jp225_pullback", "JP225", "index"),
       "ETH Keltner": ("trades_eth_keltner", "ETH", "crypto"), "BTC Keltner": ("trades_btc_keltner", "BTC", "crypto")}


def income_system():
    out = []
    for n, (db, sym, cl) in DBS.items():
        d = pd.read_sql("select * from trades", sqlite3.connect(ROOT / f"data/{db}.db"))
        d["ot"], d["ct"] = to_ny(d.open_time), to_ny(d.close_time)
        for r in d.itertuples():
            stop = abs(float(r.open_price) - float(r.sl))
            if stop <= 0:
                continue
            R = float(r.pnl) / float(r.risk_amount)
            if cl == "metal":
                R -= 0.07 / stop                                  # $7 a lot = $0.07 an ounce
            elif cl == "crypto":
                R -= 0.0008 * float(r.open_price) / stop          # 0.04% of position value a side
            out.append((r.ot.value, r.ct.value, n, sym, 1 if r.direction == "LONG" else -1, R,
                        float(r.open_price) / stop, cl))
    V = pickle.load(open(ROOT / "results/daytrade/vbo_multi_trades.pkl", "rb"))
    for n, sym, f in (("US100 breakout", "US100", "us100cash"), ("US500 breakout", "US500", "us500cash")):
        px = pd.read_csv(ROOT / f"data/{f}_d1.csv", parse_dates=["time"]).set_index("time").close.sort_index()
        for r in V[sym + "Cash"]["trades"].itertuples():
            p = float(px.asof(r.date)) if r.date >= px.index[0] else float(px.iloc[0])
            out.append(((r.date + pd.Timedelta(hours=10)).value, (r.date + pd.Timedelta(hours=15, minutes=55)).value,
                        n, sym, int(r.dir), float(r.m), p / float(r.dist), "index"))
    return out


def both(s1, s2):
    return s1 + s2                                               # hedging is handled in the engine


# ------------------------------------------------------------------ challenges (fractions of the starting balance)
C = {
    "A Promo 100K 2-step ($99)": dict(price=99, size=100_000, exam=[(0.10, 0.03, 0.08, 3), (0.05, 0.03, 0.08, 3)],
                                      exam_float=False, f_daily=0.03, f_max=0.08, f_trail=False, f_float="guard",
                                      pdays=4, cons=0.40, bw=True, cap1=0.02, capn=0.02, keep=0.03, floor_up=True,
                                      split=0.80, daycap=0.04),
    "B GOAT 100K 2-step ($248)": dict(price=248, size=100_000, exam=[(0.08, 0.04, 0.10, 3), (0.06, 0.04, 0.10, 3)],
                                      exam_float=False, f_daily=0.04, f_max=0.10, f_trail=False, f_float="guard",
                                      pdays=4, cons=None, bw=False, cap1=0.06, capn=None, keep=0.0, floor_up=False,
                                      split=0.80, daycap=0.04),
    "C GOAT 100K 1%-floating ($165)": dict(price=165, size=100_000, exam=[(0.08, 0.04, 0.10, 3), (0.06, 0.04, 0.10, 3)],
                                           exam_float=True, f_daily=0.04, f_max=0.10, f_trail=False, f_float="hard",
                                           pdays=4, cons=None, bw=False, cap1=0.06, capn=None, keep=0.0, floor_up=False,
                                           split=0.80, daycap=0.04),
    "D Premium 100K 2-step ($225)": dict(price=225, size=100_000, exam=[(0.10, 0.03, 0.10, 3), (0.06, 0.03, 0.10, 3)],
                                         exam_float=False, f_daily=0.03, f_max=0.10, f_trail=False, f_float="guard",
                                         pdays=7, cons=None, bw=True, cap1=0.06, capn=None, keep=0.0, floor_up=False,
                                         split=0.85, daycap=0.04),
    "E 1-step 100K ($207)": dict(price=207, size=100_000, exam=[(0.10, 0.03, 0.06, 3)],
                                 exam_float=False, f_daily=0.03, f_max=0.06, f_trail=False, f_float="guard",
                                 pdays=4, cons=None, bw=False, cap1=0.06, capn=None, keep=0.0, floor_up=False,
                                 split=0.80, daycap=0.04),
    "F Instant GOAT 50K ($244)": dict(price=244, size=50_000, exam=[],
                                      exam_float=True, f_daily=0.03, f_max=0.06, f_trail=True, f_float="hard",
                                      pdays=5, cons=0.15, bw=False, cap1=None, capn=None, keep=0.0, floor_up=False,
                                      split=0.80, daycap=None),
}
LEV_EXAM = {"metal": 20.0, "index": 20.0, "crypto": 2.0}
LEV_FUND = {"metal": 10.0, "index": 10.0, "crypto": 2.0}
R_EXAM = (0.0025, 0.005, 0.0075, 0.01)
R_FUND = (0.003, 0.0045, 0.009)
MIN_RISK = 0.001
OPT = {"guard": True, "slip": 0.0, "fund_cap": 0.009, "r_exam": R_EXAM, "r_fund": R_FUND}


def dkey(t):
    return (t + H7) // DAY                                       # trading day: 5 pm to 5 pm New York


class Acct:
    """One account phase. Fixed-size risk; the guard shrinks or skips trades so stops cannot break the limits."""

    def __init__(self, r, cap, daily, maxl, trail, lev, float_mode, daycap=None):
        self.r, self.cap, self.daily, self.maxl, self.trail, self.lev = r, cap, daily, maxl, trail, lev
        self.float_mode, self.daycap = float_mode, daycap
        self.bal, self.peak, self.floor = 0.0, 0.0, -maxl
        self.open = []                                           # heap: (ct, seq, pnl, risk, sym, d, margin)
        self.seq = 0
        self.day = {}
        self.trades = []                                         # closed pnl (for best vs worst)
        self.events = 0                                          # floating-loss events
        self.breach = None

    def floor_now(self):
        return self.peak - self.maxl if self.trail else self.floor

    def float_check(self, t):
        lo = sum(min(x[2], 0.0) for x in self.open)
        if lo <= -0.01 + 1e-12:
            self.events += 1
            if self.float_mode == "hard":
                self.breach = ("floating 1%", t)

    def close_until(self, t):
        while self.open and self.open[0][0] <= t and self.breach is None:
            ct, _, pnl, risk, sym, d, mg = heapq.heappop(self.open)
            k = dkey(ct)
            before = self.day.get(k, 0.0)
            after = before + pnl
            if self.daycap is not None and after > self.daycap:  # funded: day profit above the cap is removed
                pnl -= after - max(self.daycap, before)
                after = before + pnl
            self.day[k] = after
            self.bal += pnl
            self.trades.append(pnl)
            if self.trail:
                self.peak = max(self.peak, self.bal)
            if -after >= self.daily - 1e-12:
                self.breach = ("daily loss", ct)
            elif self.bal <= self.floor_now() + 1e-12:
                self.breach = ("max loss", ct)
            yield ct

    def try_open(self, tr, t):
        ot, ct, name, sym, d, R, npr, cl = tr
        if any(x[4] == sym and x[5] != d for x in self.open):    # no hedging
            return False
        orisk = sum(x[3] for x in self.open)
        if OPT["guard"]:
            room = min(self.cap - orisk,
                       self.daily - 0.005 + min(self.day.get(dkey(t), 0.0), 0.0) - orisk,
                       self.bal - orisk - (self.floor_now() + 0.005))
            risk = min(self.r, room)
            if risk < MIN_RISK:
                return False
        else:
            risk = self.r                                        # every bot at its fixed risk, no account guard
        if R < 0:
            R -= OPT["slip"]                                     # stress: stops fill worse than planned
        mg = risk * npr / self.lev[cl]
        if sum(x[6] for x in self.open) + mg > 0.8 * (1.0 + self.bal):
            return False
        self.seq += 1
        heapq.heappush(self.open, (ct, self.seq, R * risk, risk, sym, d, mg))
        self.float_check(t)
        return True

    def stuck(self):
        return OPT["guard"] and not self.open and self.bal - (self.floor_now() + 0.005) < MIN_RISK

    def pdays(self, since_key=None):
        return sum(1 for k, v in self.day.items() if v >= 0.005 - 1e-12 and (since_key is None or k >= since_key))


def exam_phase(T, i0, t0, target, daily, maxl, need, r, float_hard, horizon=730 * DAY):
    cap = 0.009 if float_hard else daily - 0.01
    a = Acct(r, cap, daily, maxl, False, LEV_EXAM, "hard" if float_hard else None)
    end = t0 + horizon
    i = i0
    while i < len(T) and T[i][0] < end:
        tr = T[i]
        for ct in a.close_until(tr[0]):
            if a.bal >= target - 1e-12 and a.pdays() >= need:
                return "pass", ct, a
        if a.breach:
            return "fail", a.breach[1], a
        if a.stuck():
            return "fail", tr[0], a
        a.try_open(tr, tr[0])
        if a.breach:
            return "fail", a.breach[1], a
        i += 1
    for ct in a.close_until(end):
        if a.bal >= target - 1e-12 and a.pdays() >= need:
            return "pass", ct, a
    if a.breach:
        return "fail", a.breach[1], a
    return "open", end, a


def funded(T, i0, t0, c, r, t_end):
    """12 months on the funded account. Returns $ paid to the user (fraction of the account size), months, breach."""
    float_mode = "hard" if c["f_float"] == "hard" else "guard"
    a = Acct(r, OPT["fund_cap"], c["f_daily"], c["f_max"], c["f_trail"], LEV_FUND, float_mode, c["daycap"])
    end = min(t0 + 365 * DAY, t_end)
    nxt, last_key, n_pay, paid = t0 + 14 * DAY, dkey(t0), 0, 0.0
    split_steps = [c["split"], 0.60, 0.40, 0.20]
    blocked_cons, blocked_bw = set(), set()                    # payout windows held up by each rule
    tstart = len(a.trades)
    i = i0

    def split_now():
        return split_steps[min(a.events, 3)] if float_mode == "guard" else c["split"]

    def try_pay(t):
        nonlocal nxt, last_key, n_pay, paid, blocked_cons, blocked_bw, tstart
        if t < nxt:
            return
        prof = a.bal - c["keep"]                                 # A keeps a cushion: its floor rises after a payout
        if prof <= 0 or a.pdays(last_key) < c["pdays"]:
            return
        per = {k: v for k, v in a.day.items() if k >= last_key}
        tot = sum(per.values())
        if c["cons"] is not None and (tot <= 0 or max(per.values()) > c["cons"] * tot + 1e-12):
            blocked_cons.add(last_key)
            return
        tr = a.trades[tstart:]
        if c["bw"] and tr and max(tr) < -min(tr):
            blocked_bw.add(last_key)
            return
        if c["capn"] is not None:
            capx = c["capn"]                                     # A: at most $2,000 a payout
        elif c["cap1"] is not None and n_pay < 2:
            capx = c["cap1"]                                     # first two payouts at most 6%
        else:
            capx = None
        amt = prof if capx is None else min(prof, capx)
        paid += amt * split_now()
        a.bal -= amt
        if c["floor_up"]:
            a.floor = 0.0                                        # floor rises to the starting balance
        if c["f_trail"]:
            a.peak = a.bal                                       # drawdown reset after a payout
        n_pay += 1
        nxt, last_key, tstart = t + 14 * DAY, dkey(t) + 1, len(a.trades)

    while i < len(T) and T[i][0] < end:
        tr = T[i]
        for ct in a.close_until(tr[0]):
            try_pay(ct)
        if a.breach or (float_mode == "guard" and a.events >= 4):
            break
        if not a.stuck():
            a.try_open(tr, tr[0])
        if a.breach or (float_mode == "guard" and a.events >= 4):
            break
        i += 1
    else:
        for ct in a.close_until(end):
            try_pay(ct)
    alive = a.breach is None and not (float_mode == "guard" and a.events >= 4) and not a.stuck()
    months = (end - t0) / (30.44 * DAY)
    return dict(paid=paid, months=months, alive=alive, n_pay=n_pay, cons=len(blocked_cons), bw=len(blocked_bw), ev=a.events,
                breach=a.breach[0] if a.breach else ("goat guard" if a.events >= 4 else ("stuck" if a.stuck() else None)))


def one_job(args):
    sname, T, cname = args[:3]
    if len(args) > 3:
        OPT.update(args[3])
    c = C[cname]
    ots = np.array([x[0] for x in T], dtype=np.int64)
    t_end = int(ots[-1])
    starts = pd.date_range("2017-01-02", "2026-05-25", freq="14D")
    rows = []
    for re_ in OPT["r_exam"] if c["exam"] else (None,):
        for s in starts:
            t0 = s.value
            i0 = int(np.searchsorted(ots, t0))
            res, t, ok = "pass", t0, True
            why = None
            for (tg, dl, ml, need) in c["exam"]:
                res, t, a = exam_phase(T, i0, t, tg, dl, ml, need, re_, c["exam_float"])
                if res != "pass":
                    ok = False
                    why = a.breach[0] if a.breach else ("stuck at floor" if res == "fail" else None)
                    break
                i0 = int(np.searchsorted(ots, t, side="right"))
            base = dict(set=sname, ch=cname, re=re_, start=s, res=res if c["exam"] else "pass", why=why,
                        months=(t - t0) / (30.44 * DAY))
            if not ok:
                rows.append(dict(base, rf=None))
                continue
            for rf in OPT["r_fund"]:
                f = funded(T, i0, t, c, rf, t_end)
                rows.append(dict(base, rf=rf, **{"f_" + k: v for k, v in f.items()}))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s1, s2 = gold_bot(), income_system()
    S = {"S1 Gold bot": sorted(s1), "S2 Income system (7 bots)": sorted(s2), "S3 Both": sorted(both(s1, s2))}
    say("Round 91 - GFT challenges replayed on our bots' backtest trades (plan: results/ROUND91_PLAN.md)")
    for k, T in S.items():
        R = np.array([x[5] for x in T])
        say(f"  {k}: {len(T)} trades {pd.Timestamp(T[0][0]):%Y-%m}..{pd.Timestamp(T[-1][0]):%Y-%m}, "
            f"average {R.mean():+.3f}R after GFT commission")
    jobs = [(k, T, c) for k, T in S.items() for c in C]
    with Pool(max(1, min(len(jobs), (os.cpu_count() or 2) - 1))) as p:
        rows = [r for part in p.map(one_job, jobs) for r in part]
    D = pd.DataFrame(rows)
    pickle.dump(D, open(OUT / "rows.pkl", "wb"))
    report(D, S)
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


def report(D, S):
    D["era"] = np.where(D.start < "2023-01-01", "2017-22", "2023-26")
    say("")
    say("A. Exams (starts every 14 days; pass = both phases; 'fail' = breach or stuck at the floor; 'open' = 24 months)")
    ex = D.drop_duplicates(["set", "ch", "re", "start"])
    for (sn, cn), g in ex.groupby(["set", "ch"], sort=False):
        if not C[cn]["exam"]:
            continue
        for re_, h in g.groupby("re"):
            parts = []
            for era, e in h.groupby("era"):
                ps = e[e.res == "pass"]
                parts.append(f"{era}: pass {100 * (e.res == 'pass').mean():3.0f}% fail {100 * (e.res == 'fail').mean():3.0f}% "
                             f"open {100 * (e.res == 'open').mean():3.0f}% median {ps.months.median() if len(ps) else np.nan:4.1f} mo")
            say(f"  {sn[:2]} {cn[:30]:30s} risk {100 * re_:.2f}% | " + " | ".join(parts))
    say("")
    say("B. Funded year (per passed account; $ = paid to you after the split; per month and per trading day)")
    F = D[D.rf.notna()].copy()
    F["usd_m"] = F.f_paid * F.ch.map(lambda c: C[c]["size"]) / F.f_months.clip(lower=0.5)
    for (sn, cn, rf), g in F.groupby(["set", "ch", "rf"], sort=False):
        parts = []
        for era, e in g.groupby("era"):
            parts.append(f"{era}: ${e.usd_m.mean():5,.0f}/mo (${e.usd_m.mean() / 21:4.0f}/day) alive {100 * e.f_alive.mean():3.0f}% "
                         f"payouts {e.f_n_pay.mean():4.1f}, windows held up: consistency {e.f_cons.mean():3.1f} best-vs-worst {e.f_bw.mean():3.1f}, "
                         f"ends: " + ",".join(f"{k} {v:.0%}" for k, v in e.f_breach.fillna("ok").value_counts(normalize=True).head(3).items()))
        say(f"  {sn[:2]} {cn[:30]:30s} funded risk {100 * rf:.2f}% | " + " | ".join(parts))
    say("")
    say("C. Expected $ per attempt = pass % x (first-year $ a month x 12) - price; chosen on 2017-22 starts")
    best = {}
    for sn in S:
        cand = []
        for cn, c in C.items():
            g = D[(D.set == sn) & (D.ch == cn)]
            for re_ in (R_EXAM if c["exam"] else (None,)):
                for rf in R_FUND:
                    out = {}
                    for era in ("2017-22", "2023-26"):
                        e = g[(g.era == era) & ((g.re == re_) if re_ is not None else True)]
                        st = e.drop_duplicates("start")
                        pp = (st.res == "pass").mean()
                        fe = e[e.rf == rf]
                        um = (fe.f_paid * c["size"] / fe.f_months.clip(lower=0.5)).mean() if len(fe) else 0.0
                        out[era] = (pp, um, pp * um * 12 - c["price"])
                    cand.append((cn, re_, rf, out))
        cand.sort(key=lambda x: -x[3]["2017-22"][2])
        say(f"  {sn}:")
        for cn, re_, rf, out in cand[:6]:
            say(f"    {cn[:30]:30s} exam {('-' if re_ is None else f'{100 * re_:.2f}%'):6s} funded {100 * rf:.2f}% | " + " | ".join(
                f"{era}: pass {100 * v[0]:3.0f}% ${v[1]:5,.0f}/mo -> ${v[2]:+7,.0f} per attempt" for era, v in out.items()))
        best[sn] = cand[0]
    say("")
    say("D. Info: share of trades whose win would pass GFT's news cap (3% of the account) at 0.45% risk; weekend-gap trades")
    for sn, T in S.items():
        R = np.array([x[5] for x in T])
        ot = pd.to_datetime([x[0] for x in T])
        ct = pd.to_datetime([x[1] for x in T])
        wk = ((ot.dayofweek == 4) & (ot.hour >= 14)) & (((ct.dayofweek == 6) & (ct.hour >= 17)) | ((ct.dayofweek == 0) & (ct.hour < 3)))
        say(f"  {sn}: wins over 6.7R {100 * np.mean(R > 6.67):.1f}% of trades (only those closing within 5 min of red news "
            f"lose the excess); weekend-gap trades {int(wk.sum())}")
    say("")
    say("E. Verdict per set (choice rule from the plan)")
    for sn, (cn, re_, rf, out) in best.items():
        ok = out["2017-22"][2] > 0 and out["2023-26"][2] > 0
        say(f"  {sn}: {cn}, exam risk {('-' if re_ is None else f'{100 * re_:.2f}%')}, funded {100 * rf:.2f}% -> "
            f"2017-22 ${out['2017-22'][2]:+,.0f}, 2023-26 ${out['2023-26'][2]:+,.0f} per attempt -> {'PASSES' if ok else 'does NOT pass'}")


def summary(D, title):
    D["era"] = np.where(D.start < "2023-01-01", "2017-22", "2023-26")
    say(title)
    for (sn, cn), g in D.groupby(["set", "ch"], sort=False):
        c = C[cn]
        for re_ in sorted(g.re.dropna().unique()) or [None]:
            for rf in sorted(g.rf.dropna().unique()):
                parts = []
                for era in ("2017-22", "2023-26"):
                    e = g[(g.era == era) & ((g.re == re_) if re_ is not None else True)]
                    pp = (e.drop_duplicates("start").res == "pass").mean()
                    fe = e[e.rf == rf]
                    um = (fe.f_paid * c["size"] / fe.f_months.clip(lower=0.5)).mean() if len(fe) else 0.0
                    fail = (e.drop_duplicates("start").res == "fail").mean()
                    parts.append(f"{era}: pass {100 * pp:3.0f}% (fail {100 * fail:3.0f}%), ${um:5,.0f}/mo funded, alive {100 * fe.f_alive.mean() if len(fe) else 0:3.0f}%"
                                 f" -> ${pp * um * 12 - c['price']:+7,.0f}/attempt")
                say(f"  {sn[:2]} {cn[:30]:30s} exam {('-' if re_ is None else f'{100 * re_:.2f}%'):6s} funded {100 * rf:.3f}% | " + " | ".join(parts))


def continuous(T, r, cap, daily):
    a = Acct(r, cap, daily, 1.0, False, LEV_FUND, None)
    taken = n = 0
    eq = []
    for tr in T:
        if tr[0] < pd.Timestamp("2017-01-02").value:
            continue
        for ct in a.close_until(tr[0]):
            eq.append((ct, a.bal))
        n += 1
        taken += a.try_open(tr, tr[0])
    for ct in a.close_until(T[-1][1] + DAY):
        eq.append((ct, a.bal))
    e = pd.Series([v for _, v in eq], index=pd.to_datetime([t for t, _ in eq]))
    dd = (e - e.cummax()).min()
    yr = e.groupby(e.index.year).last().diff().fillna(e.groupby(e.index.year).last().iloc[0])
    return taken, n, dd, min(a.day.values()), yr


def extra():
    """Checks added AFTER the first results (not pre-registered): no-guard setup, slippage stress, the account path."""
    s1, s2 = gold_bot(), income_system()
    S = {"S1 Gold bot": sorted(s1), "S2 Income system (7 bots)": sorted(s2)}
    say("")
    say("F. Extra checks (added after seeing A-E, so not pre-registered)")
    T = S["S2 Income system (7 bots)"]
    for r, cap in ((0.0045, 0.009), (0.0030, 0.009), (0.00125, 1.0)):
        tk, n, dd, wd, yr = continuous(T, r, cap, 1.0)
        say(f"  F1 income system 2017-26 as ONE $100K account, {100 * r:.3f}% a trade, open-risk cap {100 * cap:.1f}%: "
            f"takes {tk} of {n} trades; worst drop {100 * dd:.1f}% (${-dd * 1e5:,.0f}); worst day {100 * wd:.2f}%; "
            f"gross $ a year: " + ", ".join(f"{y} {v * 1e5:+,.0f}" for y, v in yr.items()))
    jobs = [(k, S[k], cn, dict(guard=False, r_exam=(0.0025, 0.005), r_fund=(0.00125,)))
            for k in ("S2 Income system (7 bots)",) for cn in ("B GOAT 100K 2-step ($248)", "C GOAT 100K 1%-floating ($165)",
                                                               "D Premium 100K 2-step ($225)", "A Promo 100K 2-step ($99)")]
    jobs += [(k, S[k], cn, dict(guard=True, slip=0.15)) for k in ("S2 Income system (7 bots)",)
             for cn in ("B GOAT 100K 2-step ($248)", "C GOAT 100K 1%-floating ($165)", "D Premium 100K 2-step ($225)")]
    with Pool(max(1, min(len(jobs), (os.cpu_count() or 2) - 1))) as p:
        parts = p.map(one_job, jobs)
    D1 = pd.DataFrame([r for part in parts[:4] for r in part])
    D2 = pd.DataFrame([r for part in parts[4:] for r in part])
    summary(D1, "  F2 NO account guard (works with today's bots unchanged): every bot risks its fixed %, max 7 open "
                "(7 x 0.125% = 0.875% < 1% floating limit)")
    summary(D2[(D2.re.isin([0.0025, 0.005, 0.0075])) & (D2.rf.isna() | D2.rf.isin([0.003, 0.0045]))],
            "  F3 slippage stress: every losing trade loses 0.15R more than planned (with the account guard)")
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write(chr(10) + chr(10).join(L))


if __name__ == "__main__":
    extra() if sys.argv[1:] == ["extra"] else main()
