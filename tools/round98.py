"""Round 98: central-bank decision drift (Thales-style) on 6 FX majors.

Plan (written before any result): results/ROUND98_PLAN.md
    python tools/round98.py          -> results/round98/results.txt (+ trades.pkl)
    python tools/round98.py random   -> random-timing control for gate survivors (appends)
Today's XM costs (round 27 "today"); live bots untouched.
"""
from __future__ import annotations

import os
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("R27_MODE", "today")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import round28 as R28  # noqa: E402

OUT = ROOT / "results/round98"
OUT.mkdir(parents=True, exist_ok=True)
DOL = 33.0
MINU = np.timedelta64(1, "m")
BANKS = {"ECB": ("EURUSD", "EUR", ["Main Refinancing Rate"], "Europe/Berlin"),
         "BoE": ("GBPUSD", "GBP", ["Official Bank Rate"], "Europe/London"),
         "BoC": ("USDCAD", "CAD", ["Overnight Rate"], "America/Toronto"),
         "RBA": ("AUDUSD", "AUD", ["Cash Rate"], "Australia/Sydney"),
         "RBNZ": ("NZDUSD", "NZD", ["Official Cash Rate"], "Pacific/Auckland"),
         "SNB": ("USDCHF", "CHF", ["Libor Rate", "SNB Policy Rate"], "Europe/Zurich")}
FF_END = pd.Timestamp("2025-04-07")
PER = {"BUILD": (2017, 2022), "CHECK": (2023, 2024), "EXAM": (2025, 2026)}
TRIES = [(e, x, ex) for e in (15, 30) for x in (0.0, 0.15, 0.30) for ex in ("X1", "X2", "X3")]
EXN = {"X1": "out after 4 h", "X2": "break-even at +1R, out after 4 h", "X3": "2R target, out after 4 h"}
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def std_time(bank, day, boc945=True):
    y = day.year
    if bank == "ECB":
        return "14:15" if day >= pd.Timestamp("2022-07-01") else "13:45"
    if bank == "BoE":
        return "12:00"
    if bank == "BoC":
        return "09:45" if (y >= 2024 and boc945) else "10:00"
    if bank == "RBA":
        return "14:30"
    if bank == "RBNZ":
        return "14:00" if y >= 2019 else "09:00"
    return "09:30"                                           # SNB


def load_events():
    d = pd.read_csv(ROOT / "data/forecasts/ff_hf_cache.csv")
    rows = []
    for bank, (sym, cur, titles, tz) in BANKS.items():
        s = d[(d.Currency == cur) & d.Event.isin(titles)]
        for dt in s.DateTime:
            scr = pd.Timestamp(dt[:19])
            if scr.hour == 0 and scr.minute == 0:            # date-only row: the listed date
                day = scr.normalize()
            else:
                day = pd.Timestamp(dt).tz_convert(tz).tz_localize(None).normalize()
            if pd.Timestamp("2016-06-01") <= day < FF_END:
                rows.append((bank, day))
    f = OUT / "cb_2025_26.csv"
    if f.exists():
        w = pd.read_csv(f)
        for _, r in w.iterrows():
            day = pd.Timestamp(r.local_date)
            if day >= FF_END:
                rows.append((r.bank, day))
    ev = pd.DataFrame(rows, columns=["bank", "day"]).drop_duplicates().sort_values(["bank", "day"])
    return ev.reset_index(drop=True)


def ny_time(bank, day, hhmm):
    tz = BANKS[bank][3]
    return pd.Timestamp(f"{day:%Y-%m-%d} {hhmm}").tz_localize(tz).tz_convert("America/New_York").tz_localize(None)


def first_at(m, T):
    j = int(np.searchsorted(m.t, np.datetime64(T), "left"))
    if j >= m.n or m.t[j] - np.datetime64(T) > 5 * MINU:
        return -1
    return j


def spike_offset(m, T):
    a = np.searchsorted(m.t, np.datetime64(T - pd.Timedelta(minutes=90)), "left")
    b = np.searchsorted(m.t, np.datetime64(T + pd.Timedelta(minutes=90)), "left")
    if b - a < 60:
        return None
    k = a + int(np.argmax(m.h[a:b] - m.l[a:b]))
    return (m.t[k] - np.datetime64(T)) / MINU


def sim1(m, j, d, dist, jend, tgt_r, be, mult):
    sp = m.sp * mult
    px = m.o[j] + (sp[j] if d > 0 else 0.0)
    stop = px - d * dist
    tgt = px + d * tgt_r * dist if tgt_r else None
    moved = False
    fill, xi = None, jend
    for i in range(j, jend + 1):
        add = sp[i] if d < 0 else 0.0
        hi, lo, op = m.h[i] + add, m.l[i] + add, m.o[i] + add
        if (lo <= stop) if d > 0 else (hi >= stop):
            fill = stop if i == j else (min(op, stop) if d > 0 else max(op, stop))
            xi = i
            break
        if i > j and tgt is not None and ((hi >= tgt) if d > 0 else (lo <= tgt)):
            fill = max(op, tgt) if d > 0 else min(op, tgt)
            xi = i
            break
        if be and not moved and ((hi - px) * d if d > 0 else (px - lo)) >= dist:
            stop, moved = px, True
    if fill is None:
        fill = m.c[jend] + (sp[jend] if d < 0 else 0.0)
    return ((fill - px) * d + m.swap(j, xi, d, px)) / dist


def task(args):
    bank, days, boc_flag = args
    sym = BANKS[bank][0]
    m = R28.Mkt(sym)
    rows, checks = [], []
    for day in days:
        for boc in ((True, False) if bank == "BoC" and day.year >= 2024 else (True,)):
            T = ny_time(bank, day, std_time(bank, day, boc))
            off = spike_offset(m, T)
            checks.append((bank, day, boc, off))
        T = ny_time(bank, day, std_time(bank, day, boc_flag))
        i0 = first_at(m, T)
        i15 = first_at(m, T + pd.Timedelta(minutes=15))
        if i0 < 0 or i15 <= i0:
            continue
        k = m.di[i0]
        a = m.atr[k]
        if not np.isfinite(a) or a <= 0:
            continue
        move = m.c[i15 - 1] - m.o[i0]
        d = 1 if move > 0 else -1
        for e in (15, 30):
            j = first_at(m, T + pd.Timedelta(minutes=e))
            if j <= i0:
                continue
            ext = m.l[i0:j].min() if d > 0 else m.h[i0:j].max()
            px = m.o[j] + (m.sp[j] if d > 0 else 0.0)
            dist = max((px - ext) * d + 0.05 * a, 0.1 * a)
            jend = int(np.searchsorted(m.t, m.t[j] + np.timedelta64(240, "m"), "left")) - 1
            if jend <= j:
                continue
            for ex in ("X1", "X2", "X3"):
                tg = 2.0 if ex == "X3" else None
                be = ex == "X2"
                R = {mu: sim1(m, j, d, dist, jend, tg, be, mu) for mu in (1.0, 1.5, 0.0)}
                rows.append(dict(bank=bank, sym=sym, day=day, yr=day.year, e=e, ex=ex, react=abs(move) / a, d=d,
                                 R=R[1.0], R15=R[1.5], R0=R[0.0], ratio=dist / a, hold=jend - j,
                                 clock=(T + pd.Timedelta(minutes=e)).strftime("%H:%M"),
                                 cont=float((m.c[jend] - m.c[i15 - 1]) * d > 0)))
    return rows, checks


def st(r):
    r = r[np.isfinite(r)]
    if len(r) < 3:
        return len(r), np.nan, np.nan, np.nan
    return len(r), r.mean(), r.mean() / r.std(ddof=1) * np.sqrt(len(r)), (r > 0).mean()


def weeks(p):
    a, b = PER[p]
    end = pd.Timestamp("2026-11-27") if b == 2026 else pd.Timestamp(f"{b + 1}-01-01")
    return (end - pd.Timestamp(f"{a}-01-01")).days / 7


def main():
    ev = load_events()
    say("ROUND 98 - central-bank decision drift, 6 FX majors (today's XM costs; $33 a trade)")
    say("Decisions per bank and period: " + "; ".join(
        f"{b} " + "/".join(str(int(((ev.bank == b) & (ev.day.dt.year >= a) & (ev.day.dt.year <= z)).sum()))
                           for a, z in PER.values()) for b in BANKS))
    # BoC release time from 2024: 09:45 or 10:00 - decided by the price check (plan)
    with Pool(1) as pool:
        _, chk = pool.map(task, [("BoC", [d for d in ev[ev.bank == "BoC"].day if d.year >= 2024], True)])[0]
    ck = pd.DataFrame(chk, columns=["bank", "day", "boc945", "off"]).dropna()
    a945 = ck[ck.boc945].off.between(0, 5).mean()
    a10 = ck[~ck.boc945].off.between(0, 5).mean()
    boc_flag = bool(a945 >= a10)
    say(f"BoC 2024+ release time check: 09:45 aligned {a945 * 100:.0f}%, 10:00 aligned {a10 * 100:.0f}% -> using "
        f"{'09:45' if boc_flag else '10:00'}")
    args = [(b, list(ev[ev.bank == b].day), boc_flag) for b in BANKS]
    with Pool(6) as pool:
        out = pool.map(task, args)
    T = pd.DataFrame([r for rows, _ in out for r in rows])
    C = pd.DataFrame([c for _, ch in out for c in ch], columns=["bank", "day", "boc945", "off"])
    T.to_pickle(OUT / "trades.pkl")
    say("Time check - share of decision days whose biggest 1-minute bar (+-90 min) is 0-5 min after the release time:")
    for b in BANKS:
        c = C[(C.bank == b) & C.off.notna()]
        if b == "BoC":
            c = c[(c.day.dt.year < 2024) | (c.boc945 == boc_flag)]
        else:
            c = c[c.boc945]
        ok = c.off.between(0, 5)
        say(f"   {b}: {ok.mean() * 100:.0f}% of {len(c)} (2024+: {ok[c.day.dt.year >= 2024].mean() * 100:.0f}% of "
            f"{(c.day.dt.year >= 2024).sum()})")
    s15 = T[(T.e == 15) & (T.ex == "X1")]
    say(f"First 15-minute move still in profit after 4 hours (from the 15-minute close): {s15.cont.mean() * 100:.0f}% of "
        f"{len(s15)} decisions; with a reaction >= 0.30 ATR: {s15[s15.react >= 0.3].cont.mean() * 100:.0f}% of "
        f"{(s15.react >= 0.3).sum()}")
    surv, best = [], None
    for e, x, ex in TRIES:
        s = T[(T.e == e) & (T.ex == ex) & (T.react >= x)]
        cells = {}
        for p, (a, b) in PER.items():
            q = s[(s.yr >= a) & (s.yr <= b)]
            cells[p] = (st(q.R.to_numpy()), st(q.R15.to_numpy())[1], st(q.R0.to_numpy())[1], q.R.sum())
        bn, bm, bt, bw = cells["BUILD"][0]
        ok = (bn >= 150 and bm > 0 and bt >= 2 and cells["CHECK"][0][1] > 0 and cells["EXAM"][0][1] > 0 and
              all(cells[p][1] > 0 for p in PER))
        if ok:
            surv.append((e, x, ex))
        if best is None or (np.isfinite(bt) and bt > best[1]):
            best = ((e, x, ex), bt)
        say(f"  E{e} x>={x:.2f} {ex} ({EXN[ex]}): " + " | ".join(
            f"{p} n {c[0][0]} ({c[0][0] / (weeks(p) / 52.18):.0f}/yr) win {c[0][3] * 100:.0f}% {c[0][1]:+.3f}R (t {c[0][2]:+.1f}) "
            f"${c[0][1] * DOL:+.2f}/trade ${c[3] * DOL / weeks(p):+.2f}/week" for p, c in cells.items()) +
            f" || no costs {cells['BUILD'][2]:+.3f}/{cells['CHECK'][2]:+.3f}/{cells['EXAM'][2]:+.3f}"
            f" 1.5x {cells['BUILD'][1]:+.3f}/{cells['CHECK'][1]:+.3f}/{cells['EXAM'][1]:+.3f} -> {'PASS gate' if ok else 'fail'}")
    (e, x, ex), _ = best
    s = T[(T.e == e) & (T.ex == ex) & (T.react >= x)]
    say(f"Per bank, best BUILD try (E{e} x>={x:.2f} {ex}): " + " | ".join(
        f"{b} " + "/".join(f"{st(s[(s.bank == b) & (s.yr >= a) & (s.yr <= z)].R.to_numpy())[1]:+.2f}" for a, z in PER.values())
        for b in BANKS))
    say(f"Gate: {len(surv)} of {len(TRIES)} pass" + (f": {surv}" if surv else ""))
    pickle.dump(surv, open(OUT / "survivors.pkl", "wb"))
    (OUT / "results.txt").write_text("\n".join(L), encoding="utf-8")


def rand_task(args):
    bank, recs, evdays = args
    m = R28.Mkt(BANKS[bank][0])
    rng = np.random.default_rng(98)
    evset = set(pd.Timestamp(x) for x in evdays)
    res = []
    for r in recs:
        vals = []
        for _ in range(200):
            for _try in range(10):
                dd = r["day"] + pd.Timedelta(days=int(rng.integers(1, 61)) * (1 if rng.random() < 0.5 else -1))
                if dd.weekday() < 5 and dd not in evset:
                    break
            hh, mm = map(int, r["clock"].split(":"))
            T = pd.Timestamp(f"{dd:%Y-%m-%d}") + pd.Timedelta(hours=hh, minutes=mm)
            j = first_at(m, T)
            if j < 0:
                vals.append(np.nan)
                continue
            a = m.atr[m.di[j]]
            if not np.isfinite(a):
                vals.append(np.nan)
                continue
            jend = min(j + r["hold"], m.n - 1)
            vals.append(sim1(m, j, r["d"], r["ratio"] * a, jend, 2.0 if r["ex"] == "X3" else None, r["ex"] == "X2", 1.0))
        res.append(vals)
    return recs, res


def random_check():
    surv = pickle.load(open(OUT / "survivors.pkl", "rb"))
    T = pd.read_pickle(OUT / "trades.pkl")
    ev = load_events()
    txt = ["", "F. Random timing control (200 draws: same pair / side / clock time / stop / exit, random non-decision day +-60)"]
    if not surv:
        txt.append("   no survivors - nothing to test")
    for e, x, ex in surv:
        s = T[(T.e == e) & (T.ex == ex) & (T.react >= x)]
        args = [(b, s[s.bank == b].to_dict("records"), list(ev[ev.bank == b].day)) for b in BANKS if (s.bank == b).any()]
        with Pool(6) as pool:
            out = pool.map(rand_task, args)
        for era, (a, z) in (("BUILD", (2017, 2022)), ("CHECK+EXAM", (2023, 2026))):
            real, draws = [], []
            for recs, res in out:
                for r, v in zip(recs, res):
                    if a <= r["yr"] <= z:
                        real.append(r["R"])
                        draws.append(v)
            D = np.nanmean(np.array(draws, float), axis=0)
            txt.append(f"   E{e} x>={x} {ex} {era}: real {np.mean(real):+.3f}R vs random {D.mean():+.3f}R, "
                       f"beats {100 * np.mean(np.mean(real) > D):.0f}%")
    print("\n".join(txt))
    with open(OUT / "results.txt", "a", encoding="utf-8") as f:
        f.write("\n".join(txt) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "random":
        random_check()
    else:
        main()
