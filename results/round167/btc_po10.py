"""PO10 on Bitcoin: cost, late entry, neighbours, random entries. Runs on XM prices (project folder)."""
import sys; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round163 as Q
V=[("stop 3, no 1m exit",3,0)]; N="stop 3, no 1m exit, to 11:00"
def get(m,**k):
    R=[]; Q.fam_a(m,R,his=(660,),vers=V,**k); return pd.DataFrame(R,columns="fam ver sym tin tout d R bp cost".split())
def rep(d,lab):
    t=pd.to_datetime(d.tin,unit="m"); y=t.dt.year; P=[d.R[(y>=a)&(y<=b)].sum() for a,b in((2016,2022),(2023,2024),(2025,2026))]; e=np.r_[0,d.R.cumsum()]; u=d.R.groupby(y).sum(); print(f"{lab:30s} n {len(d)} win {100*(d.R>0).mean():.0f}% avg {d.R.mean():+.2f}R tot {d.R.sum():+.0f} periods {P[0]:+.0f} {P[1]:+.0f} {P[2]:+.0f} t {d.R.mean()/d.R.std()*len(d)**.5:.1f} drop {(np.maximum.accumulate(e)-e).max():.0f} years up {(u>0).sum()}/{len(u)}"); return t
m=Q.M("BTCUSD"); sp=m.sp.copy(); d=get(m); t=rep(d,"XM spread today"); print("   by year",d.R.groupby(t.dt.year).sum().round(1).to_dict(),"trades",d.groupby(t.dt.year).size().to_dict()); print("   hold hours median",((d.tout-d.tin)/60).median().round(1),"buys",d.R[d.d>0].sum().round(),(d.d>0).sum(),"sells",d.R[d.d<0].sum().round(),"weekday",d.R.groupby(t.dt.dayofweek).sum().round().to_dict()); print("   without best 10",round(d.R.sort_values()[:-10].sum()))
for k in (0,.15,.3,2,3): m.sp=sp*k; rep(get(m),f"spread x {k}")
m.sp=sp
for s in (1,2,3,5): rep(get(m,shift=s),f"candles shifted {s} min")
for tf in (5,8,12,15,20,30): rep(get(m,tf=tf),f"{tf}m candles")
for lv in (70,80,90,110,120,130): rep(get(m,lv=lv),f"level {lv}")
for lo,hi in ((0,180),(180,360),(360,570),(660,780),(780,900)):
    R=[]; Q.fam_a(m,R,lo=lo,his=(hi,),vers=V); rep(pd.DataFrame(R,columns="fam ver sym tin tout d R bp cost".split()),f"signals {lo//60}:{lo%60:02d}-{hi//60}:00 NY")
a=m.at
for L in (1,3,5): m.at=lambda z,L=L:a(z+L); rep(get(m),f"{L} min late")
m.at=a; rng=np.random.default_rng(1); b=m.bars(10); mi=b["end"]%1440; pool=np.flatnonzero((mi>=570)&(mi<=660)&(np.arange(len(mi))>100)); S=[]
for _ in range(300):
    r=[]
    for k in np.sort(rng.choice(pool,len(d),replace=False)):
        j=m.at(b["end"][k]); 
        if j<0: continue
        s=1 if rng.random()<(d.d>0).mean() else -1; e=int(np.searchsorted(m.t,b["end"][k]//1440*1440+959))
        if e<=j+1: continue
        g,x=Q.walk(m,j,s,3*b["A"][k],Q.INF,e); r.append(g/(3*b["A"][k]))
    S.append(np.mean(r))
S=np.array(S); print("random entries same hours: avg",S.mean().round(3),"best of 300",S.max().round(3),"as good",(S>=d.R.mean()).mean())
