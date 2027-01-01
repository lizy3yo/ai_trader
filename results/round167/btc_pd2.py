"""Yesterday's high/low break, Bitcoin 15m: neighbours, random entries, real ticks, overlap with PO10."""
import sys,glob,io,contextlib; sys.path.insert(0,"results/round167"); import numpy as np,pandas as pd
with contextlib.redirect_stdout(io.StringIO()): import btc_pd as P
from btc_big import rep,T,o
f=P.pdb(); X=P.book(*f,15,1.5,2); X.to_pickle("results/round167/btc_pd.pkl"); rep("base $12",X); rep("buys",X[X.z>0]); rep("sells",X[X.z<0]); we=X.t.dt.dayofweek>=5; rep("weekend",X[we]); rep("weekdays",X[~we]); print("   without best 40",round(X.R.sort_values()[:-40].sum()))
for S,R in ((1,3),(1.5,1),(1.5,1.5),(1.5,3),(2,1.5),(2,2),(2,3),(3,2)): rep(f"stop {S} target {R}",P.book(*f,15,S,R))
for m in (10,12,20,30): g=P.pdb(m); rep(f"{m}m candles",P.book(*g,m,1.5,2))
for hld in (60,120,360,600): rep(f"out after {hld} min",P.book(*f,15,1.5,2,hold=hld))
b=P.bars(15); st=b.index.to_numpy(); a=b.a.to_numpy(); s=np.r_[np.nan,np.sign(np.diff(b.close.to_numpy()))]; hr=b.index.hour.to_numpy(); rng=np.random.default_rng(1); fh=pd.DatetimeIndex(f[0]).hour; pool={h:np.flatnonzero((hr==h)&np.isfinite(s)&(s!=0)) for h in range(24)}; S=[]
for _ in range(25):
    i=np.sort(np.concatenate([rng.choice(pool[h],int((fh==h).sum())) for h in range(24) if (fh==h).any()])); S.append(P.book(st[i],s[i],a[i],15,1.5,2).R.mean())
print("   same hours, random candle followed: avg",np.mean(S).round(3),"best of 25",max(S).round(3))
Z=[np.load(x) for x in sorted(glob.glob("data/ticks/btcusd_*.npz"))]; t,B,A=(np.concatenate([z[k] for z in Z]) for k in("time_msc","bid","ask")); q=np.argsort(t,kind="stable"); t,B,A=t[q],B[q],A[q]; t=pd.to_datetime(t,unit="ms").tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").tz_convert("America/New_York").tz_localize(None); k=~t.isna(); t=t[k].as_unit("ms").asi8; B,A=B[k],A[k]; M=(A+B)/2; out=[]
for r in X[(X.t>=pd.Timestamp(t[0],unit="ms"))&(X.t<=pd.Timestamp(t[-1],unit="ms")-pd.Timedelta("5h"))].itertuples():
    t0=int(r.t.value//10**6); j=np.searchsorted(t,t0+1000); e=np.searchsorted(t,t0+240*60000); w=r.z*(M[j:e]-M[j]); h=np.flatnonzero((w<=-r.D)|(w>=2*r.D)); q=h[0] if len(h) else len(w)-1; out.append((r.g/r.D,w[q]/r.D,(w[q]-(A[j]-B[j]+A[j+q]-B[j+q])/2)/r.D))
z=np.array(out); print("   TICKS n",len(z),"before cost: minute model",z[:,0].mean().round(3),"ticks",z[:,1].mean().round(3),"| at real XM spread",z[:,2].mean().round(3))
po=pd.read_pickle("results/round167/btc_po10.pkl"); d1=X.groupby(X.t.dt.normalize()).R.sum(); d2=po.groupby(po.t.dt.normalize()).R.sum(); j=pd.concat([d1,d2],axis=1).fillna(0); print("   PO10 days",len(d2),"also a break day",d2.index.isin(d1.index).sum(),"daily correlation",round(j.corr().iloc[0,1],2))
