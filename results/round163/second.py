"""Second calculation of PO10 on US100 (stop 3 ATR and no stop, both with the 1m exit, to 11:00) from the raw file, plain loops, own code."""
import pandas as pd, numpy as np, json
d=pd.read_csv("data/m1/us100cash_m1.csv",usecols=["time","open","high","low","close"],parse_dates=["time"]); d["t"]=d.time.dt.tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None); d=d.dropna().drop_duplicates("t").set_index("t").sort_index(); d=d[d.index>="2015-12-30"]
z=np.load("data/backtests/r163/US100Cash.npz"); sp=pd.Series(z["sp"],index=pd.to_datetime(z["t"],unit="m")).reindex(d.index).to_numpy()
def po(o):
    pc=o.close.shift(); tr=pd.concat([o.high-o.low,(o.high-pc).abs(),(o.low-pc).abs()],axis=1).max(axis=1); a=tr.ewm(alpha=1/14,adjust=False).mean(); return ((o.close-o.close.ewm(span=21,adjust=False).mean())/(3*a)*100).ewm(span=3,adjust=False).mean(),a
b=d.resample("10min").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna(); p,a=po(b); p1=po(d)[0].to_numpy(); O,H,Lo=(d[k].to_numpy() for k in("open","high","low")); T=d.index; pv=p.shift()
ev=pd.DataFrame(dict(p=p,pv=pv,a=a)); ev["end"]=ev.index+pd.Timedelta(minutes=10); ev["x"]=np.where((ev.p>100)&(ev.pv<=100),1,np.where((ev.p<-100)&(ev.pv>=-100),-1,0)); ev=ev[ev.x!=0]
for name,mult in(("no stop",None),("stop 3",3)):
    R=[]; free=pd.Timestamp("2000")
    for q in ev.itertuples():
        m=q.end.hour*60+q.end.minute
        if not 570<=m<=660: continue
        i=T.searchsorted(q.end)
        if i>=len(T) or T[i]>q.end+pd.Timedelta(minutes=5) or T[i]<=free: continue
        E=O[i]+sp[i] if q.x>0 else O[i]; D=(mult or 1e9)*q.a; opp=ev[(ev.x==-q.x)&(ev.end>T[i])].end; lim=min(q.end.normalize()+pd.Timedelta(minutes=959),opp.iloc[0] if len(opp) else pd.Timestamp.max); k=i; out=None
        while out is None:
            if T[k]>=lim: out=O[k]
            elif k>=i+2 and q.x*p1[k-1]<=-95: out=O[k]
            elif q.x>0 and Lo[k]<=E-D: out=min(E-D,O[k]) if k>i else E-D
            elif q.x<0 and H[k]+sp[k]>=E+D: out=(max(E+D,O[k]+sp[k]) if k>i else E+D)-sp[k]
            if out is None: k+=1
        R.append(q.x*(out+(sp[k] if q.x<0 else 0)-E)/((mult or 2)*q.a)); free=T[k]
    R=np.array(R); print(name,len(R),"trades, wins %.1f%%, total %+.1fR"%(100*(R>0).mean(),R.sum()))
