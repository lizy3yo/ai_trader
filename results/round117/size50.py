"""Round 117 follow-up (user: 'what if we have a prop firm of 50,000'): the same GFT 2 Step GOAT rules and ten bots on $50K vs $100K, with real lot rounding (XM lot sizes, today's prices).
Same settings as the round 117 pick (exam 0.25%, funded 0.1%) and its stress; plus the 30 Nov - 22 Dec 2026 replay in $ on that account."""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import round117 as Q
G = Q.G; CH = Q.CH
SYM = {"GOLD": "GOLD", "US500": "US500Cash", "US100": "US100Cash", "JP225": "JP225Cash", "BTC": "BTCUSD", "ETH": "ETHUSD"}


def specs():
    o = {}
    for s, x in SYM.items():
        e = json.loads((ROOT / f"data/{x.lower()}_econ.json").read_text()); d = pd.read_pickle(ROOT / f"results/december/{x}.pkl"); px = float(list(d.values())[0].close.iloc[-1])
        o[s] = (px * e["tick_value"] / e["tick_size"], e["volume_min"], e["volume_step"])
    return o


def rounded(T, usd, sp):
    """R x (what the rounded lots really risk / the wanted $); below the smallest lot the bot takes it up to 1.5x the wanted risk, else skips."""
    out = []
    for t in T:
        n, vmin, st = sp[t[3]]; per = n / t[6]
        lots = np.floor(usd / per / st + 1e-9) * st
        if lots < vmin: lots = vmin if vmin * per <= 1.5 * usd else 0
        if lots: out.append(t[:5] + (t[5] * lots * per / usd,) + t[6:])
    return out


def job(a):
    T, size, rnd, slip, re_, rf, sp = a
    G.OPT.update(guard=False, slip=slip)
    Te, Tf = (rounded(T, size * re_, sp), rounded(T, size * rf, sp)) if rnd else (T, T)
    oe, of = (np.array([x[0] for x in z], dtype=np.int64) for z in (Te, Tf)); rows = []
    for s in pd.date_range("2017-01-02", "2026-05-25", freq="14D"):
        t = s.value; res = "pass"; t0 = t
        for tg, dl, ml, need in CH["exam"]:
            res, t, _ = G.exam_phase(Te, int(np.searchsorted(oe, t, side="right" if t != t0 else "left")), t, tg, dl, ml, need, re_, False)
            if res != "pass": break
        r = dict(start=s, res=res, mo=(t - t0) / (30.44 * G.DAY))
        if res == "pass":
            f = G.funded(Tf, int(np.searchsorted(of, t, side="right")), t, CH, rf, int(of[-1])); r.update(pay=f["paid"] * size * 0.97 / max(f["months"], .5), alive=f["alive"])
        rows.append(r)
    return size, rnd, slip, pd.DataFrame(rows), len(Te), len(Tf)


if __name__ == "__main__":
    sp = specs(); T = sorted(G.income_system() + G.gold_bot() + Q.adds()); L = []
    say = lambda s: (print(s), L.append(s))
    jobs = [(T, z, r, s, .0025, .001, sp) for z, r in ((100_000, False), (100_000, True), (50_000, True)) for s in (0.0, 0.15)]
    with Pool(6) as p: res = p.map(job, jobs, chunksize=1)
    for z, r, s, d, a, b in res:
        for era, g in d.groupby(np.where(d.start < "2023-01-01", "2017-22", "2023-26")):
            ok = g[g.res == "pass"]
            say(f"${z:,} {'real lots' if r else 'no rounding'}{' STRESS' if s else ''} {era}: pass {100 * len(ok) / len(g):.0f}% fail {100 * (g.res == 'fail').mean():.0f}%, {ok.mo.median():.1f} months, paid ${ok.pay.mean():,.0f} a month (middle ${ok.pay.median():,.0f}), "
                f"alive {100 * ok.alive.mean():.0f}% | trades {a} / {b} of {len(T)}")
    t = pd.read_pickle(ROOT / "results/december/trades.pkl"); t = t[t.set == "3.5%"]; c = t.sort_values("close_time").R.cumsum().to_numpy(); dip = (c - np.maximum.accumulate(np.r_[0, c])[1:]).min()
    day = t.groupby(t.close_time.str[:10]).R.sum().min()
    for z in (50_000,):
        for nm, r in (("exam 0.25%", .0025), ("funded 0.1%", .001)): say(f"30 Nov - 22 Dec on ${z:,}, {nm} = ${z * r:.0f} a trade: ${c[-1] * z * r:+,.0f}, worst dip ${dip * z * r:,.0f}, worst day ${day * z * r:,.0f} (limits: day ${.04 * z:,.0f}, total ${.1 * z:,.0f})")
    Path(__file__).with_name("size50.txt").write_text("\n".join(L), encoding="utf-8")
