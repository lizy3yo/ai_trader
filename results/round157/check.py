"""Second calculation, own code from the raw CSV: US100, 5m close .35 ADR from the 9:30 open, stop 2 ATR, 5R or 3:55 PM"""
import pandas as pd, numpy as np
d=pd.read_csv("data/m1/us100cash_m1.csv",usecols=["time","open","high","low","close"],parse_dates=["time"])
d.index=d.time.dt.tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
d=d[d.index.notna()].drop(columns="time"); d=d[~d.index.duplicated()]
b=d.resample("5min").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna()
tr=pd.concat([b.high-b.low,(b.high-b.close.shift()).abs(),(b.low-b.close.shift()).abs()],axis=1).max(axis=1)
b["atr"]=tr.ewm(alpha=1/14,adjust=False).mean()
s=d.between_time("09:30","15:54"); hist=[]; out=[]
bs=b.between_time("09:30","15:50"); bs={k:v for k,v in bs.groupby(bs.index.normalize())}
P=pd.read_pickle("results/round157/US100Cash.pkl"); P=P[(P.tf==5)&(P.p==.35)&(P.kind=="E0")].copy(); P["date"]=pd.to_datetime(P.day,unit="D"); spr=P.set_index("date").sp
for day,x in s.groupby(s.index.normalize()):
    if len(x)<=308 or x.index[0].minute>32: continue
    adr=np.mean(hist[-14:]) if len(hist)>=14 else None; hist.append(x.high.max()-x.low.min())
    if adr is None: continue
    O=x.open.iloc[0]
    for t,c in bs[day].iterrows():
        end=t+pd.Timedelta(minutes=5)
        if abs(c.close-O)>=.35*adr:
            w=x[x.index>=end]; sp=spr.get(day,1.5)
            if len(w)<2: break
            up=c.close>O; D=2*c.atr; px=w.open.iloc[0]+(sp if up else 0); r=None
            for n,(o,h,l) in enumerate(zip(w.open,w.high,w.low)):
                if up:
                    if l<=px-D: r=min(o,px-D)-px if n else -D; break
                    if n and h>=px+5*D: r=max(o,px+5*D)-px; break
                else:
                    if h+sp>=px+D: r=px-max(o+sp,px+D) if n else -D; break
                    if n and l+sp<=px-5*D: r=px-min(o+sp,px-5*D); break
            if r is None:
                k=d.index.searchsorted(day+pd.Timedelta(minutes=955)); q=d.open.iloc[k]; r=q-px if up else px-q-sp
            out.append((day,1 if up else -1,r/D)); break
        if end.hour*60+end.minute>870: break
o=pd.DataFrame(out,columns=["date","d2","r2"]).set_index("date"); m=P.set_index("date").join(o,how="outer")
print("mine",len(P),"own code",len(o),"both",m[["d","d2"]].notna().all(axis=1).sum(),"same side",(m.d==m.d2).sum(),"same result (.1R)",((m["S2 5"]-m.r2).abs()<.1).sum(),"total $",round(750*P["S2 5"].sum()),round(750*o.r2.sum()))
