"""Second code for the Bitcoin 5m RSI-2 fade: RSI(2) under 10 with the 1h close above its 50 EMA: buy; over 90 below it: sell. Out when RSI(2) is back over / under 50 (at most 12 candles), stop 2.5 ATR(14)."""
import glob,sys,numpy as np,pandas as pd
def sig(c5):
    """c5: 5m candles (open high low close), index = start"""
    c=c5.close; d=c.diff(); up=d.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); r=(100-100/(1+up/dn.replace(0,np.nan))).fillna(100).to_numpy()
    pc=c.shift(); atr=(np.fmax(c5.high,pc)-np.fmin(c5.low,pc)).rolling(14).mean().to_numpy(); h=c.resample("1h").last().dropna(); s=np.sign(h-h.ewm(span=50,adjust=False).mean()); s.index=s.index+pd.Timedelta("1h"); tr=s.reindex(c.index+pd.Timedelta("5min"),method="ffill").to_numpy(); rp=np.r_[50,r[:-1]]
    L=(r<10)&(rp>=10)&(tr>0); S=(r>90)&(rp<=90)&(tr<0); i=np.flatnonzero((L|S)&(atr>0)); i=i[(i>100)&(i<len(c)-20)]; dd=np.where(L[i],1,-1); x=np.full(len(i),12)
    for k in range(12,0,-1): q=np.where(dd>0,r[i+k]>50,r[i+k]<50); x=np.where(q,k,x)
    return i,dd,x,atr
def rep(lab,t,R,g=None):
    y=pd.DatetimeIndex(t).year; u=pd.Series(R).groupby(y).sum(); print(f"{lab:26s} n {len(R)} win {100*(R>0).mean():.0f}% avg {R.mean():+.4f}R t {R.mean()/R.std()*len(R)**.5:+.1f} by year",{int(a):round(b) for a,b in u.items()},flush=True)
if __name__=="__main__":
    d=pd.read_csv("data/m1/btcusd_m1.csv",usecols=["time","open","high","low","close","spread"]); d.index=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); d=d[~d.index.duplicated()]; c5=d.resample("5min").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna(); i,dd,x,atr=sig(c5)
    T=d.index.to_numpy(); o,h,l=(d[k].to_numpy(float) for k in("open","high","low")); st=c5.index.to_numpy(); rec=d.spread.to_numpy(float); n=len(T); res={}
    for late in (0,1,2):
        j=np.searchsorted(T,st[i]+np.timedelta64(5+late,"m")); e=np.searchsorted(T,st[i+x]+np.timedelta64(5+late,"m")); ok=(j<n-100)&(e<n-1)&(e>j); ok&=(T[np.minimum(j,n-1)]-st[i]<=np.timedelta64(7+late,"m"))&(st[i]>=np.datetime64("2017-01-01"))
        J,E,D,A=j[ok],e[ok],dd[ok],2.5*atr[i][ok]; px=o[J]; ex=o[E].copy(); stop=px-D*A
        for k in range(0,int((E-J).max())):
            q=J+k<E; a=np.where(q,J+k,J); hit=q&np.where(D>0,l[a]<=stop,h[a]>=stop)&np.isnan(res.get(("h",late),np.full(len(J),np.nan))); 
            if k==0: done=np.zeros(len(J),bool)
            hit&=~done; ex[hit]=np.where(D[hit]>0,np.minimum(stop[hit],np.where(k>0,o[a[hit]],stop[hit])),np.maximum(stop[hit],np.where(k>0,o[a[hit]],stop[hit]))); done|=hit
        g=D*(ex-px); t=T[J]
        for lab,c in (("no cost",0),("$6",6/90000),("$12",12/90000),("$20",20/90000),("XM $40",40/90000)):
            if late==0 or lab in("$6","$12"): rep(f"{late} min late {lab}",t,(g-c*px)/A)
        y=pd.DatetimeIndex(t).year; print("   $ per bitcoin before cost by year",{int(k):round(v,2) for k,v in pd.Series(g).groupby(y).mean().items()}," as 1/10000 of price",{int(k):round(v,2) for k,v in pd.Series(1e4*g/px).groupby(y).mean().items()})
    Z=[np.load(f) for f in sorted(glob.glob("data/ticks/btcusd_*.npz"))]; t,B,K=(np.concatenate([z[k] for z in Z]) for k in("time_msc","bid","ask")); ok=(B>0)&(K>=B); t,B,K=t[ok],B[ok],K[ok]; q=np.argsort(t,kind="stable"); t,B,K=t[q],B[q],K[q]; M=(B+K)/2
    print("TICKS",pd.Timestamp(t[0],unit="ms"),pd.Timestamp(t[-1],unit="ms"),"spread median $",np.median(K-B).round(1),"price",np.median(M).round())
    for nm,P in (("signal from bid",B),("signal from mid",M)):
        s=pd.Series(P,pd.to_datetime(t,unit="ms")).resample("5min").ohlc().dropna(); i,dd,x,atr=sig(s); ss=s.index.to_numpy().astype("datetime64[ms]").astype("int64")
        for ms in (0,1000,3000,10000):
            j=np.searchsorted(t,ss[i]+300000+ms); e=np.searchsorted(t,ss[i+x]+300000+ms); ok=(e<len(t))&(e>j); ok[ok]&=(t[j[ok]]-ss[i][ok]-300000)<60000; J,E,D,A=j[ok],e[ok],dd[ok],2.5*atr[i][ok]; out=[]
            for a,b,z,w in zip(J,E,D,A):
                u=np.flatnonzero(z*(M[a:b]-M[a])<=-w); out.append(z*(M[a+u[0] if len(u) else b]-M[a]))
            g=np.array(out); print(f"   {nm}, {ms/1000:g} s late: n {len(g)} before cost ${g.mean():+.2f} a bitcoin (t {g.mean()/g.std()*len(g)**.5:.1f}), at $6 {g.mean()-6:+.2f}, $12 {g.mean()-12:+.2f}, real XM spread {np.mean(g-(K[J]-B[J]+K[E]-B[E])/2):+.2f}")
