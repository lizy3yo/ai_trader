"""What does PO10 (stop 3 ATR, 1m exit, to 11:00) add to First push and the US100 breakout, and what size does it need? -> adds.txt"""
import numpy as np, pandas as pd, json
d=pd.read_pickle("results/round163/all.pkl"); g=d[(d["mult"]==1)&(d.fam=="A PO10")&(d.sym=="US100Cash")&(d.ver=="stop 3, to 11:00")].copy(); g["dt"]=pd.to_datetime(g.tin,unit="m"); g["day"]=g.dt.dt.normalize(); L=[]
def bot(f):
    b=pd.read_csv(f"data/backtests/config_{f}.csv",parse_dates=["open_time","close_time"]); b["R"]=b.pnl/b.risk_amount; b["day"]=b.open_time.dt.normalize(); b["ny"]=b.open_time.dt.tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None); return b[b.open_time>="2016-11-01"]
P,V=bot("push_us100"),bot("team_us100"); f=g.drop_duplicates("day").set_index("day")
for n,b in(("First push",P),("US100 breakout",V)):
    q=b.copy(); q["po"]=q.day.map(f.dt); q["pd"]=q.day.map(f.d); s=q.direction.map({"LONG":1,"SHORT":-1}); same=(q.pd==s); bef=same&(q.po<=q.ny+pd.Timedelta(minutes=1)); aft=same&~bef
    L.append(f"{n}: entry hours {q.ny.dt.hour.min()}-{q.ny.dt.hour.max()} NY | PO10 already said the same side: {bef.sum()} trades {q.R[bef].mean():+.2f}R; PO10 came later (cannot be known): {aft.sum()} {q.R[aft].mean():+.2f}R; all {len(q)} {q.R.mean():+.2f}R")
    for a,z in(("2016","2023"),("2023","2025"),("2025","2027")): w=bef&(q.day>=a)&(q.day<z); L.append(f"    {a}-{int(z)-1} with PO10 first: {w.sum()} trades {q.R[w].sum():+.0f}R")
D=pd.DataFrame({"PO10":g.groupby("day").R.sum(),"First push":P.groupby("day").R.sum(),"US100 breakout":V.groupby("day").R.sum()}).fillna(0); D=D[D.index<="2026-11-26"]
def st(n,x):
    c=np.r_[0,x.cumsum()]; dd=(np.maximum.accumulate(c)-c).max(); p=[x[(x.index>=a)&(x.index<z)].sum()*33/k for a,z,k in(("2017","2023",72),("2023","2025",24),("2025","2027",22.9))]; m=x.groupby(x.index.to_period("M")).sum()*33; L.append(f"{n:46} $33: a month {p[0]:.0f} / {p[1]:.0f} / {p[2]:.0f}, worst drop ${33*dd:.0f}, total ${33*x.sum():.0f}, total per $ of drop {x.sum()/dd:.1f}, months up {100*(m>0).mean():.0f}%, worst month ${m.min():.0f}")
st("PO10",D.PO10); st("First push",D["First push"]); st("US100 breakout",D["US100 breakout"]); st("PO10 + US100 breakout, half each",(D.PO10+D["US100 breakout"])/2); st("First push + US100 breakout, half each",(D["First push"]+D["US100 breakout"])/2); st("PO10 + First push, half each",(D.PO10+D["First push"])/2); st("all three, a third each",D.sum(axis=1)/3)
import sys; sys.path.insert(0,"tools"); import round163 as X
m=X.M("US100Cash"); r=g[g.dt>="2025-12-01"]; D3=[m.sp[np.searchsorted(m.t,t)]/c for t,c in zip(r.tin,r.cost)]; L.append(f"stop in points since Dec 2025: middle {np.median(D3):.0f} (10-90% {np.quantile(D3,.1):.0f}-{np.quantile(D3,.9):.0f}); smallest lot 0.1 risks ${np.median(D3)*.1:.2f} (Micro at a tenth, not confirmed: ${np.median(D3)*.01:.2f}); trades a month {len(g)/120:.1f}; held: middle {int((g.tout-g.tin).median())} min, under 30 min {100*((g.tout-g.tin)<30).mean():.0f}%")
for y in(0.05,.15): x=(g.R-y*(g.R<0)); L.append(f"losers {y}R worse: total {x.sum():.0f}R, 2025-26 {x[g.dt>='2025'].sum():.0f}R")
print("\n".join(L)); open("results/round163/adds.txt","w").write("\n".join(L))
