import sys; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round168 as W,quick as K,order as O
W.signals=O.mk(8); m,S=K.sig(); T,B,A=(np.load(K.TMP/f"{x}.npy",mmap_mode="r") for x in("T","B0","A0")); s=S[5]
t=pd.DatetimeIndex(m.t[s.j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64"); w=(t>=T[0])&(t<T[-1]); q,t=s[w].copy(),t[w]; i=np.searchsorted(T,t); k=T[np.minimum(i,len(T)-1)]-t<60000; q,t,i=q[k],t[k],i[k]; d=q.d.to_numpy(); up=d>0; en=np.where(up,A[i],B[i]); H={"30s":30,"1m":60,"5m":300,"15m":900,"35m":2100,"60m":3600}
for n,x in H.items():
    e=np.minimum(np.searchsorted(T,t+x*1000),len(T)-1); q[n]=5*d*(np.where(up,B[e],A[e])-en); r=q[n]; z=r+5*((A[i]-B[i])+(A[e]-B[e]))/2; print("ticks",n,"n",len(r),"win",round(100*(r>0).mean()),"avg win",round(r[r>0].mean(),2),"avg loss",round(r[r<=0].mean(),2),"avg",round(r.mean(),2),"total",round(r.sum()),"no cost total",round(z.sum()),"t",round(z.mean()/z.std()*len(z)**.5,1))
q["time"]=pd.to_datetime(t,unit="ms"); q["manila"]=q.time+pd.Timedelta("5h"); q["entry"]=en
print(q[q.time.dt.strftime("%m-%d").isin(["10-14","10-15","10-16"])][["manila","d","entry",*H]].round(2).to_string())
k=np.flatnonzero(q.time==pd.Timestamp("2026-10-15 10:30"))[0]; a,b=i[k],np.searchsorted(T,t[k]+2100000); print("that trade: spread",A[a]-B[a],"lowest on way",5*(B[a:b].min()-A[a]),"best",5*(B[a:b].max()-A[a]))
s=s[m.t[s.j]>=np.datetime64("2017-01-01")]; j=s.j.to_numpy(); d=s.d.to_numpy()
for h in(15,35,60):
    x=np.minimum(j+h,m.n-1); o=(m.t[x]-m.t[j])<=np.timedelta64(h+10,"m"); g=5*d[o]*(m.o[x[o]]-m.o[j[o]]); c=5*np.where(d[o]>0,m.sp[j[o]],m.sp[x[o]]); y=pd.DatetimeIndex(m.t[j[o]]).year; r=pd.Series(g-c); print("since 2017 hold",h,"n",len(r),"win",round(100*(r>0).mean()),"XM",round(r.sum()),"0.11",round((g-.55).sum()),"zero",round(g.sum()),r.groupby(y).sum().round().to_dict())
