"""Second code, Bitcoin 15m: (1) first close past yesterday's high/low: follow; (2) first 15/60m range from 19:00 New York breaks, then closes back inside: fade. Out after 4 hours."""
import numpy as np,pandas as pd,sys; sys.path.insert(0,"results/round167")
from btc_big import d,T,o,h,l,n,rep
def book(st,s,a,mins,S,RR,late=0,cost=12/90000,gate=None,hold=240):
    out=[]
    for t0,z,A in zip(st,s,a):
        t1=t0+np.timedelta64(mins+late,"m"); j=int(np.searchsorted(T,t1))
        if not A>0 or j>=n-5 or T[j]-t1>np.timedelta64(3,"m") or t0<np.datetime64("2017-01-01"): continue
        p=o[j]; D=S*A; k=cost*p
        if gate and k/D>gate: continue
        e=min(int(np.searchsorted(T,T[j]+np.timedelta64(hold,"m"))),n-1); sl,tp=p-z*D,p+z*RR*D; H,L=h[j:e],l[j:e]; a1=np.flatnonzero(L<=sl if z>0 else H>=sl); b1=np.flatnonzero(H>=tp if z>0 else L<=tp); x1=a1[0] if len(a1) else 9999; y1=b1[0] if len(b1) else 9999
        g=-D if x1<=y1 and x1<9999 else RR*D if y1<9999 else z*(o[e]-p); out.append((T[j],(g-k)/D,g,p,D,z))
    return pd.DataFrame(out,columns="t R g p D z".split())
def bars(m):
    b=d.resample(f"{m}min").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna(); pc=b.close.shift(); b["a"]=(np.fmax(b.high,pc)-np.fmin(b.low,pc)).rolling(14).mean(); b["day"]=b.index.normalize(); return b
def pdb(m=15):
    b=bars(m); D=b.groupby("day").agg(h=("high","max"),l=("low","min")).shift(); H=b.day.map(D.h).to_numpy(); L=b.day.map(D.l).to_numpy(); c=b.close.to_numpy(); pc=np.r_[np.nan,c[:-1]]; pH,pL=np.r_[np.nan,H[:-1]],np.r_[np.nan,L[:-1]]; up=(c>H)&(pc<=pH); dn=(c<L)&(pc>=pL); i=np.flatnonzero(up|dn); i=i[~pd.Series(b.day.to_numpy()[i]).duplicated().to_numpy()]; return b.index.to_numpy()[i],np.where(up[i],1,-1),b.a.to_numpy()[i]
def orf(r,m=15,start=1140):
    b=bars(m); mi=(b.index.hour*60+b.index.minute).to_numpy(); c=b.close.to_numpy(); day=b.day.to_numpy(); q=b[(mi>=start)&(mi<start+r)].groupby("day").agg(h=("high","max"),l=("low","min")); H=b.day.map(q.h).to_numpy(); L=b.day.map(q.l).to_numpy(); w=(mi>=start+r)&(mi<start+r+240)&np.isfinite(H); out=[]
    k=np.flatnonzero(w&((c>H)|(c<L))); k=k[~pd.Series(day[k]).duplicated().to_numpy()]
    for i in k:
        z=1 if c[i]>H[i] else -1; j=i+1
        while j<len(c) and w[j] and day[j]==day[i]:
            if (z>0 and c[j]<H[i]) or (z<0 and c[j]>L[i]): out.append((j,-z)); break
            j+=1
    i=np.array([x[0] for x in out]); return b.index.to_numpy()[i],np.array([x[1] for x in out]),b.a.to_numpy()[i]
for nm,f,S,R in (("yesterday break 15m",pdb(),1.5,2),("yesterday break 15m",pdb(),1,2),("yesterday break 5m",pdb(5),1.5,2),("evening range 60 fade",orf(60),4,1.5),("evening range 15 fade 5m",orf(15,5),4,1.5)):
    m=5 if "5m" in nm and "15m" not in nm else 15
    u=rep(f"{nm} {S}/{R} $12",book(*f,m,S,R)); print("  ",u.round().astype(int).to_dict())
    for lab,k in (("$6",dict(cost=6/9e4)),("$18",dict(cost=18/9e4)),("XM $40",dict(cost=40/9e4)),("$12 1 min late",dict(late=1)),("$12 5 min late",dict(late=5))): rep(f"  {lab}",book(*f,m,S,R,**k))
