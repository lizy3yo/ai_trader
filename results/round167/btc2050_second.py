"""Second code for the 20/50 cross on Bitcoin 5m, plus real ticks. 4h candles and days start 17:00 New York."""
import sys,glob; sys.path.insert(0,"results/round167"); import numpy as np,pandas as pd
import io,contextlib
from btc_big import d,T,o,h,l,n,rep
ew=lambda s,k:s.ewm(span=k,adjust=False).mean()
def signals(b5,b4):
    c=b5.close; e1,e2=ew(c,20),ew(c,50); up=(e1>e2).to_numpy(); x=np.r_[False,up[1:]!=up[:-1]]; pc=c.shift(); atr=(np.fmax(b5.high,pc)-np.fmin(b5.low,pc)).rolling(14).mean().to_numpy()
    q=pd.DataFrame({"a":np.sign(b4.close-ew(b4.close,200)),"b":np.sign(ew(b4.close,20)-ew(b4.close,50))}); q.index=b4.index+pd.Timedelta("4h"); end=b5.index+pd.Timedelta("5min"); q=q.reindex(end,method="ffill"); s=np.where(up,1,-1); mi=end.hour*60+end.minute
    k=x&(q.a.to_numpy()==s)&(q.b.to_numpy()==s)&(mi>=180)&(mi<=LAST); i=np.flatnonzero(k); return end.to_numpy()[i],s[i],np.where(s[i]>0,b5.low.to_numpy()[i]-atr[i],b5.high.to_numpy()[i]+atr[i])
LAST=720
agg={"open":"first","high":"max","low":"min","close":"last"}
g4=lambda x:x.resample("4h",offset="1h").agg(agg).dropna()
b4=g4(d); E,S,K=signals(d.resample("5min").agg(agg).dropna(),b4)
def run(cost,RR=5,late=0):
    out=[];busy=-1
    for t,z,k in zip(E,S,K):
        j=int(np.searchsorted(T,t+np.timedelta64(late,"m")))
        if j>=n-10 or j<=busy or t<np.datetime64("2017-01-01"): continue
        p=o[j]; D=z*(p-k)
        if D<=0: continue
        e=min(j+7200,n-1); a=j; step=600; g=None
        while a<e:
            b=min(a+step,e); H,L=h[a:b],l[a:b]; s=np.flatnonzero(L<=k if z>0 else H>=k); w=np.flatnonzero(H>=p+RR*D if z>0 else L<=p-RR*D); s=s[0] if len(s) else 1<<30; w=w[0] if len(w) else 1<<30
            if min(s,w)<1<<30:
                x=a+min(s,w); g=(z*((min(k,o[x]) if z>0 else max(k,o[x]))-p) if x>j else -D) if s<=w else RR*D; break
            a=b
        if g is None: x=e; g=z*(o[e]-p)
        busy=x; out.append((T[j],(g-cost/9e4*p)/D,g,p,D,z,(T[x]-T[j])/np.timedelta64(1,"h"),T[x]))
    return pd.DataFrame(out,columns="t R g p D z hold tx".split())
X=run(12); X.to_pickle("results/round167/btc2050.pkl"); u=rep("2nd code $12",X); print(u.round().astype(int).to_dict()); rep("$6",run(6)); rep("$24",run(24)); rep("XM $40",run(40)); rep("buys",X[X.z>0]); rep("sells",X[X.z<0]); we=X.t.dt.dayofweek>=5; rep("weekend",X[we]); rep("weekdays",X[~we]); print("hold hours",X.hold.describe(percentiles=[.5,.9]).round(1).to_dict(),"past 17:00 NY",round(100*((X.t+pd.Timedelta("7h")).dt.date!=(X.tx+pd.Timedelta("7h")).dt.date).mean()),"%; stop $ 2026",X[X.t.dt.year==2026].D.median().round(),"without best 60 winners",round(X.R.sort_values()[:-60].sum()))
Z=[np.load(x) for x in sorted(glob.glob("data/ticks/btcusd_*.npz"))]; t,B,A=(np.concatenate([z[k] for z in Z]) for k in("time_msc","bid","ask")); q=np.argsort(t,kind="stable"); t,B,A=t[q],B[q],A[q]; ix=pd.to_datetime(t,unit="ms").tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").tz_convert("America/New_York").tz_localize(None); k=~ix.isna(); t=ix[k].as_unit("ms").asi8; B,A=B[k],A[k]; M=(A+B)/2; out=[];busy=0
for e,z,kk in zip(E,S,K):
    e0=int(pd.Timestamp(e).value//10**6)
    if e0<t[0] or e0>t[-1]-6*864*10**5 or e0<=busy: continue
    j=np.searchsorted(t,e0+1000); p=M[j]; D=z*(p-kk)
    if D<=0: continue
    f=min(np.searchsorted(t,t[j]+5*864*10**5),len(t)-1); w=z*(M[j:f]-p); h1=np.flatnonzero((w<=-D)|(w>=5*D)); q=h1[0] if len(h1) else len(w)-1; busy=t[j+q]; out.append((w[q]/D,(A[j]-B[j]+A[j+q]-B[j+q])/2/D,12/9e4*p/D))
z=np.array(out); mdl=X[(X.t>=pd.Timestamp(t[0],unit="ms"))&(X.t<=pd.Timestamp(t[-1],unit="ms")-pd.Timedelta("6D"))]; print("TICKS",len(z),"trades before cost",z[:,0].mean().round(3),"at $12",(z[:,0]-z[:,2]).mean().round(3),"at XM",(z[:,0]-z[:,1]).mean().round(3),"win",round(100*(z[:,0]>0).mean()),"| minute model same days",len(mdl),"before cost",(mdl.g/mdl.D).mean().round(3),"at $12",mdl.R.mean().round(3))
