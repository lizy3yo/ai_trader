"""Second code for 'gold evening long': buy 18:00 New York Mon-Thu, sell 03:00, stop 2 x ATR(14, 1h). Every start and end hour around it."""
import numpy as np,pandas as pd,sys
d=pd.read_csv("data/m1/gold_m1.csv",usecols=["time","open","high","low","close","spread"]); t=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S").dt.tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
d=d.assign(t=t).dropna(subset=["t"]).sort_values("t").drop_duplicates("t"); T=d.t.to_numpy().astype("datetime64[m]"); o,h,l,c=(d[k].to_numpy(float) for k in ("open","high","low","close")); rec=d.spread.to_numpy(float)*.01; n=len(T)
x=d.set_index("t").resample("1h").agg({"high":"max","low":"min","close":"last"}).dropna(); pc=x.close.shift(); atr=pd.Series(np.fmax(x.high,pc)-np.fmin(x.low,pc),x.index).rolling(14).mean(); ae=(x.index+pd.Timedelta("1h")).to_numpy().astype("datetime64[m]"); av=atr.to_numpy()
yr=pd.DatetimeIndex(T.astype("datetime64[ns]")).year.to_numpy(); k=np.median((rec/c)[T>=T[-1]-np.timedelta64(365,"D")]); xm=np.where(rec>0,rec,k*c)
for y in np.unique(yr): q=yr==y; xm[q]*=min(1,k/np.median(xm[q]/c[q]))
days=np.arange(np.datetime64("2015-02-01"),np.datetime64("2026-11-27"))
def run(a,b,dow=(0,1,2,3),sk=2.,late=0,side=1):
    """a, b = minutes after midnight New York of the entry day (b may pass 1440)"""
    D=days[np.isin((days.astype("int64")+3)%7,dow)]; e=D.astype("datetime64[m]")+np.timedelta64(a+late,"m"); j=np.searchsorted(T,e); ok=(j<n-700); j,e,D=j[ok],e[ok],D[ok]; ok=(T[j]-e)<=np.timedelta64(10,"m"); j,D=j[ok],D[ok]
    z=D.astype("datetime64[m]")+np.timedelta64(b,"m"); xx=np.searchsorted(T,z)-1; ok=(z-T[np.maximum(xx,0)]<=np.timedelta64(15,"m"))&(xx>j); j,xx=j[ok],xx[ok]; A=av[np.searchsorted(ae,T[j],"right")-1]; out=[]
    for p,q,s in zip(j,xx,sk*A):
        px=o[p]; st=px-side*s; w=np.flatnonzero((l[p:q+1]<=st) if side>0 else (h[p:q+1]>=st)); m=p+w[0] if len(w) else q; f=c[q] if not len(w) else ((min(st,o[m]) if side>0 else max(st,o[m])) if m>p else st); out.append((T[p],side*(f-px),s,c[p],xm[p],m))
    return pd.DataFrame(out,columns="t g s px xm m".split())
def rep(r,lab,cost):
    v=(r.g-cost)/r.s; y=r.t.dt.year; P=[v[(y>=a)&(y<=b)].mean() for a,b in((2015,2022),(2023,2024),(2025,2026))]; u=v.groupby(y).sum(); print(f"{lab:34s} n {len(r)} win {100*(v>0).mean():.0f}% avg {v.mean():+.3f}R t {v.mean()/v.std()*len(v)**.5:+.1f} periods {P[0]:+.3f} {P[1]:+.3f} {P[2]:+.3f} years up {(u>0).sum()}/{len(u)}")
if __name__=="__main__":
    r=run(1080,1620); G=3550
    for lab,cc in (("no cost",0),("A 0.11",.11/G*r.px),("B 0.19",.19/G*r.px),("Zero measured 0.22",.22/G*r.px),("B x 3",.57/G*r.px),("XM today, real minute",r.xm+.07/G*r.px)): rep(r,lab,cc)
    print("XM spread at entry, $",r.xm[r.t.dt.year==2026].median().round(2),"day median",np.median(xm[yr==2026]).round(2),"| avg stop 2026 $",r.s[r.t.dt.year==2026].mean().round(1),"| avg before cost $ 2026",r.g[r.t.dt.year==2026].mean().round(2)); B=.19/G
    for late in (1,5,15,30,60): q=run(1080,1620,late=late); rep(q,f"{late} min late",B*q.px)
    for w,nm in zip(range(5),("Mon","Tue","Wed","Thu","Fri")): q=run(1080,1620,dow=(w,)); rep(q,nm,B*q.px) if len(q)>50 else None
    q=run(1080,1620,dow=(6,)); rep(q,"Sun",B*q.px); q=run(1080,1620,side=-1); rep(q,"SELL instead",B*q.px)
    for sk in (1,3,50): q=run(1080,1620,sk=sk); rep(q,f"stop {sk} ATR",B*q.px)
    print("grid t at B: rows start hour, cols end hour"); E=[1260,1320,1380,1440,1500,1560,1620,1680,1740,1800,1860,1920]; rows={}
    for a in range(1080,1560,60): rows[a//60%24]={b//60%24:round(float((lambda q:(lambda v:v.mean()/v.std()*len(v)**.5)((q.g-B*q.px)/q.s))(run(a,b))),1) for b in E if b>a}
    print(pd.DataFrame(rows).T.to_string())
