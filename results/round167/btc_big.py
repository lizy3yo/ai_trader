"""Second code: Bitcoin 15m candle bigger than K x ATR(14): follow it. Stop S ATR, target RR x stop, out after 60 minutes. Cost as a fixed share of price."""
import glob,numpy as np,pandas as pd
d=pd.read_csv("data/m1/btcusd_m1.csv",usecols=["time","open","high","low","close","spread"]); d.index=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); d.index=d.index.tz_localize('Europe/Athens',ambiguous='NaT',nonexistent='NaT').tz_convert('America/New_York').tz_localize(None); d=d[d.index.notna()]; d=d[~d.index.duplicated()].sort_index()
T=d.index.to_numpy(); o,h,l,c=(d[k].to_numpy(float) for k in("open","high","low","close")); n=len(T)
def sig(c15,K):
    pc=c15.close.shift(); tr=np.fmax(c15.high,pc)-np.fmin(c15.low,pc); a=tr.rolling(14).mean().shift().to_numpy(); r=(c15.high-c15.low).to_numpy(); s=np.sign((c15.close-c15.open).to_numpy()); i=np.flatnonzero((r>K*a)&(s!=0)); i=i[i>50]; return c15.index.to_numpy()[i],s[i],a[i]
c15=d.resample("15min").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna()
def run(K,S,RR,late=0,cost=12/90000,gate=None,hold=60,rnd=None):
    st,s,a=sig(c15,K); ok=st>=np.datetime64("2017-01-01"); st,s,a=st[ok],s[ok],a[ok]
    if rnd is not None: s=rnd.choice([-1,1],len(s))
    out=[]
    for t0,z,A in zip(st,s,a):
        t1=t0+np.timedelta64(15+late,"m"); j=int(np.searchsorted(T,t1))
        if j>=n-5 or T[j]-t1>np.timedelta64(3,"m"): continue
        p=o[j]; D=S*A; k=cost*p
        if gate and k/D>gate: continue
        e=int(np.searchsorted(T,T[j]+np.timedelta64(hold,"m"))); e=min(e,n-1); sl,tp=p-z*D,p+z*RR*D; H,L=h[j:e],l[j:e]
        a1=np.flatnonzero(L<=sl if z>0 else H>=sl); b1=np.flatnonzero(H>=tp if z>0 else L<=tp); x1=a1[0] if len(a1) else 9999; y1=b1[0] if len(b1) else 9999
        g=-D if x1<=y1 and x1<9999 else RR*D if y1<9999 else z*(o[e]-p)
        out.append((T[j],(g-k)/D,g,p,D,z))
    return pd.DataFrame(out,columns="t R g p D z".split())
def rep(lab,x):
    y=x.t.dt.year; u=x.R.groupby(y).sum(); P=[u[(u.index>=a)&(u.index<=b)].sum() for a,b in((2017,2022),(2023,2024),(2025,2026))]; e=np.r_[0,x.R.cumsum()]; print(f"{lab:34s} n {len(x)} win {100*(x.R>0).mean():.0f}% avg {x.R.mean():+.3f}R t {x.R.mean()/x.R.std()*len(x)**.5:+.1f} periods {P[0]:+.0f} {P[1]:+.0f} {P[2]:+.0f} drop {(np.maximum.accumulate(e)-e).max():.0f} years up {(u>0).sum()}/{len(u)}",flush=True); return u
if __name__=="__main__":
    u=rep("x3 1.5/1.5 $12",run(3,1.5,1.5)); print("  ",u.round().astype(int).to_dict())
    for nm,q in {"$6":6,"$20":20,"$30":30,"XM $40":40}.items(): rep(f"x3 1.5/1.5 {nm}",run(3,1.5,1.5,cost=q/90000))
    for L in (1,2,5): rep(f"x3 1.5/1.5 $12, {L} min late",run(3,1.5,1.5,late=L))
    for K,S,R in ((2.5,1.5,1.5),(3.5,1.5,1.5),(4,1.5,1.5),(3,1,1.5),(3,2,1.5),(3,1.5,2),(3,1.5,3),(3,2.5,1)): rep(f"x{K} {S}/{R} $12",run(K,S,R))
    for q in (30,120,240): rep(f"x3 1.5/1.5 $12 hold {q}",run(3,1.5,1.5,hold=q))
    rg=np.random.default_rng(1); S=[run(3,1.5,1.5,rnd=rg).R.mean() for _ in range(20)]; print("   same moments, coin-flip side: avg",np.mean(S).round(3),"best of 20",max(S).round(3))
    Z=[np.load(f) for f in sorted(glob.glob("data/ticks/btcusd_*.npz"))]; t,B,A=(np.concatenate([z[k] for z in Z]) for k in("time_msc","bid","ask")); q=np.argsort(t,kind="stable"); t,B,A=t[q],B[q],A[q]; M=(A+B)/2; s15=pd.Series(M,pd.to_datetime(t,unit="ms")).resample("15min").ohlc().dropna(); st,s,a=sig(s15,3); st=st.astype("datetime64[ms]").astype("int64")
    for ms in (0,1000,5000,60000):
        r=[];x=[]
        for t0,z,w in zip(st,s,a):
            j=np.searchsorted(t,t0+900000+ms); e=np.searchsorted(t,t0+900000+ms+3600000)
            if e>=len(t) or e<=j or t[j]-t0-900000-ms>60000: continue
            D=1.5*w; m=z*(M[j:e]-M[j]); k=np.flatnonzero((m<=-D)|(m>=1.5*D)); q=k[0] if len(k) else e-j-1; r.append(m[q]/D); x.append((m[q]-(A[j]-B[j]+A[j+q]-B[j+q])/2)/D); 
        r=np.array(r); print(f"   TICKS {ms/1000:g} s late: n {len(r)} before cost {r.mean():+.3f}R (t {r.mean()/r.std()*len(r)**.5:.1f}), real XM spread {np.mean(x):+.3f}R")
