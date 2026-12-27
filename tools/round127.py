"""Round 127: the by-hand set on a GFT 1 Step $100K against the 2 Step GOAT. Plan: results/ROUND127_PLAN.md
    python tools/round127.py [stress] -> results/round127/results[_stress].txt;  python tools/round127.py check -> check.txt"""
import itertools
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import round126 as R  # noqa: E402
OUT = R.Y.ROOT / "results/round127"
RULE = {"1 Step": ((.10,), .03, .06), "2 Step": ((.08, .06), .04, .10)}
RG, RC = (0, .002, .003, .004, .005, .006, .0075), (0, .0005, .001, .0015, .002)
COMBO = [c for c in itertools.product(RG, RC) if any(c)]
OLD = (.0075, .002)


def exam(d0, c, rule):
    targets, dl, ml = rule
    t = d0
    for target in targets:
        left = 730 - (t - d0)
        if left < 30 or t >= R.ND - 30:
            return "open", t
        fall, mn, cl, _, _ = R.daily(t, 730, *c)
        bad = np.flatnonzero((fall >= dl) | (mn <= -ml))
        ok = np.flatnonzero((np.cumsum(cl) >= target - 1e-12) & (np.cumsum(cl >= .005 - 1e-12) >= 3))
        b, o = (bad[0] if len(bad) else 9999), (ok[0] if len(ok) else 9999)
        if b <= o and b < left:
            return "fail day" if fall[b] >= dl else "fail total", t + b
        if o >= left:
            return "open", t + left
        t += int(o) + 1
    return "pass", t


def funded(d0, c, rule, days=365):
    _, dl, ml = rule
    fall, mn, cl, f, ev = R.daily(d0, days, *c)
    paid, taken, acct, last, n_pay, hits, good, inside, wins, by = 0.0, 0.0, 0.0, 0, 0, 0, 0, False, [], {}
    for d, v in ev:
        by.setdefault(d, []).append(v)
    for d in range(len(cl)):
        if fall[d] >= dl:
            return paid, "day"
        if mn[d] - taken <= -ml:
            return paid, "total"
        hit = f[d] <= -.01 + 1e-12
        hits += hit and not inside
        inside = hit
        if hits >= 4:
            return paid, "guard"
        g = min(cl[d], .04)
        taken += cl[d] - g
        acct += g
        good += g >= .005 - 1e-12
        wins += by.get(d, [])
        if d - last >= 14 and acct > 0 and good >= 4 and wins and max(wins) >= -min(wins):
            a = min(acct, .06) if n_pay < 2 else acct
            paid += a * (.8, .6, .4, .2)[hits] * .97
            acct, taken, last, n_pay, good, wins = acct - a, taken + a, d, n_pay + 1, 0, []
    return paid, "alive"


def job(a):
    d0, name = a
    r = RULE[name]
    o = d0, name, {c: exam(d0, c, r) for c in COMBO}, {c: funded(d0, c, r) for c in COMBO}
    R.TR["c"].clear()
    return o


def whole(a):
    """Paid in the first 24 months after buying: exam, then funded for the time left."""
    d0, name, ce, cf = a
    res, t = exam(d0, ce, RULE[name])
    left = 730 - (t - d0)
    out = (0.0, res) if res != "pass" or left < 1 else funded(t, cf, RULE[name], left)
    R.TR["c"].clear()
    return d0, name, out[0], res


def main(slip):
    L, nm = [], lambda c: f"gold {100 * c[0]:.2f}% crypto {100 * c[1]:.2f}%"

    def say(s):
        print(s, flush=True)
        L.append(s)
    t = R.prep(slip)
    era = lambda d: int(d >= 6 * 365 + 1)  # noqa: E731
    with Pool(4, R.init, (t,)) as p:
        res = p.map(job, [(s, n) for n in RULE for s in R.START], chunksize=4)
        S = {}
        for n in RULE:
            for c in COMBO:
                for e in (0, 1):
                    q = [r for r in res if r[1] == n and era(r[0]) == e]
                    x, f = [r[2][c] for r in q], [r[3][c] for r in q]
                    S[n, c, e] = (100 * np.mean([z[0] == "pass" for z in x]), 100 * np.mean([z[0][:4] == "fail" for z in x]), np.median([(z[1] - r[0]) / 30.44 for z, r in zip(x, q) if z[0] == "pass"] or [99]),
                                  1e5 / 12 * np.mean([z[0] for z in f]), 100 * np.mean([z[1] != "alive" for z in f]), "/".join(f"{100 * np.mean([z[1] == k for z in f]):.0f}" for k in ("day", "total", "guard")))
        ce = max((c for c in COMBO if S["1 Step", c, 0][1] <= 5), key=lambda c: (S["1 Step", c, 0][0], -S["1 Step", c, 0][2]))
        cf = max((c for c in COMBO if S["1 Step", c, 0][4] <= 5), key=lambda c: S["1 Step", c, 0][3])
        if slip:                                                                 # the plain pick, not a new one
            ce, cf = PICK
        say(f"=== {'STRESS ' if slip else ''}1 Step pick on 2017-22: exam {nm(ce)}, funded {nm(cf)}")

        def line(n, c):
            a, b = S[n, c, 0], S[n, c, 1]
            return f"{n} {nm(c)}: exam pass {a[0]:.0f} / {b[0]:.0f}%, failed {a[1]:.0f} / {b[1]:.0f}%, {a[2]:.1f} / {b[2]:.1f} months | funded ${a[3]:,.0f} / ${b[3]:,.0f} a month, lost {a[4]:.0f}% ({a[5]}) / {b[4]:.0f}% ({b[5]})"
        for c in COMBO:
            say("  " + line("1 Step", c))
        say("  2-step for comparison: " + line("2 Step", OLD))
        jobs = [(s, n, a, b) for n, a, b in (("1 Step", ce, cf), ("2 Step", OLD, OLD)) for s in R.START if s + 730 <= R.ND]
        w = p.map(whole, jobs, chunksize=4)
    for n in RULE:
        for e in (0, 1):
            v = np.array([z[2] for z in w if z[1] == n and era(z[0]) == e]) * 1e5
            say(f"  first 24 months from buying, {n} {('2017-22', '2023-24')[e]} ({len(v)} starts): average ${v.mean():,.0f}, middle ${np.median(v):,.0f}, nothing paid {100 * (v == 0).mean():.0f}%")
    if not slip:
        R.init(t)
        for c in dict.fromkeys((ce, cf)):
            fall, _, cl, _, ev = R.daily(0, R.ND, *c)
            b = np.array(c) @ R.build(0, R.ND)[0]                                  # by closing hour (the first version added trades in opening order)
            say(f"  {nm(c)}: worst day {100 * fall.max():.2f}% (limit 3%), worst drop ${1e5 * (np.maximum.accumulate(np.r_[0, b]) - np.r_[0, b]).max():,.0f} (limit $6,000)")
    (OUT / f"results{'_stress' if slip else ''}.txt").write_text("\n".join(L), encoding="utf-8")
    return ce, cf


def check():
    """2-step rules must give round 126's own numbers; 1-step rules against a plain hour-by-hour account."""
    sys.path.insert(0, str(R.Y.ROOT / "results/round126"))
    src = (R.Y.ROOT / "results/round126/check.py").read_text(encoding="utf-8").split('if __name__')[0].replace(">= .04:", ">= .03:").replace("<= -.10", "<= -.06").replace("Path(__file__)", "Path(FILE)")
    K = {"FILE": str(R.Y.ROOT / "results/round126/check.py")}
    exec(src, K)
    t = R.prep(0.0)
    R.init(t)
    random.seed(2)
    bad, kinds = [0, 0, 0], {}
    for _ in range(150):
        c, s = random.choice(COMBO), random.choice(R.START)
        f2 = R.funded(s, *c)
        g2 = funded(s, c, RULE["2 Step"])
        bad[0] += R.exam(s, *c) != exam(s, c, RULE["2 Step"]) or f2[2] != g2[1] or abs(f2[0] - g2[0]) > 1e-9
        c = random.choice(COMBO + [(.01, .003), (.0075, .003)] * 8)
        a, f = exam(s, c, RULE["1 Step"]), funded(s, c, RULE["1 Step"])
        x, d = K["walk"](t, s, *c, "exam", .10, 730)
        bad[1] += a[0] != x or (x == "pass" and a[1] != d + 1)
        g = K["walk"](t, s, *c, "funded", days=365)
        bad[2] += f[1] != g[1] or abs(f[0] - g[0]) > 1e-9
        for k in (a[0], f[1]):
            kinds[k] = kinds.get(k, 0) + 1
        R.TR["c"].clear()
    s = f"150 random starts: 2-step against round 126 different {bad[0]}; 1-step against the plain account: exam different {bad[1]}, funded different {bad[2]}; endings seen {kinds}"
    print(s)
    (OUT / "check.txt").write_text(s, encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    else:
        PICK = main(0.0)
        main(.15)
