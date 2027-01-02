import sys,time; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K,order as O
TP=(2.5,5,7.5,10,15,20)
def green(b,d):
    a,m,g=(Z.ema(b["C"],k)*d for k in(8,13,21)); c=b["C"]*d; on=(a>m)&(a>g); hit=on&(c>b["O"]*d)&(c>a)&(c>m)&(c>g)
    run=np.cumsum(np.r_[True,on[1:]&~on[:-1]]); h=np.flatnonzero(hit); o=np.zeros(len(on),bool); o[h[np.r_[True,run[h][1:]!=run[h][:-1]]]]=True; return o,(a<m)&(a<g)
t0=time.time(); T=np.load(K.TMP/"T.npy"); P={sp:(np.load(K.TMP/f"B{n}.npy",mmap_mode="r"),np.load(K.TMP/f"A{n}.npy",mmap_mode="r")) for n,sp in enumerate(K.SP)}; rows=[];mo=[]
for en,f in(("ORDER",O.mk(8)),("GREEN",green)):
    W.signals=f; m,S=K.sig(); s=S[5]; b=m.bars(5,1,(8,13)); ix=np.searchsorted(b["end"],s.j.to_numpy()); s["edge"]=np.where(s.d>0,b["L"][ix],b["H"][ix])
    t=pd.DatetimeIndex(m.t[s.j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64"); w=(t>=T[0])&(t<T[-1]-400000); q,t=s[w],t[w]; I=np.searchsorted(T,t); k=T[I]-t<60000; q,t,I=q[k],t[k],I[k]; E=np.searchsorted(T,t+300000)-1; mon=pd.DatetimeIndex(t.astype("datetime64[ms]")).strftime("%Y-%m")
    for sp,(B,A) in P.items():
        cells={(x,st):np.empty(len(I)) for x in TP for st in("edge","swing","none")}; pk=[]
        for n,(i,z,d,sw,ed) in enumerate(zip(I,E,q.d,q.sl,q.edge)):
            z=max(z,i+1); px=float(A[i] if d>0 else B[i]); g=5*d*(np.asarray((B if d>0 else A)[i+1:z+1])-px); pk.append(g.max())
            for st,sl in(("edge",5*max(d*(px-ed),.3)),("swing",5*sw if sw>0 else 1e9),("none",1e9)):
                h=g<=-sl; a=int(np.argmax(h)) if h.any() else 1<<40
                for x in TP:
                    u=g>=x; c=int(np.argmax(u)) if u.any() else 1<<40; cells[x,st][n]=x if c<a else g[a] if a<1<<40 else g[-1]
        pk=np.array(pk)
        if sp!=0: print(en,"spread",sp,"signals",len(pk),"wick ever up $x in the next candle, %:",{x:round(100*(pk>=x).mean()) for x in(.01,)+TP})
        for (x,st),g in cells.items():
            for tr in("both","4h"):
                v=g[q.tr.to_numpy()] if tr=="4h" else g; c=np.r_[0,v.cumsum()]; rows.append((en,tr,st,x,sp,len(v),round(100*(v>0).mean()),round(v[v>0].mean(),1),round(v[v<=0].mean(),1),round(v.mean(),2),round(v.sum()),round((np.maximum.accumulate(c)-c).max()),round(v.min()),round(v.mean()/v.std()*len(v)**.5,1)))
            mo+= [(en,st,x,sp,a,len(z),round(z.sum()),round(100*(z>0).mean())) for a,z in pd.Series(g).groupby(mon)]
R=pd.DataFrame(rows,columns="entry trend stop take spread n win avgwin avgloss avg$ total$ drop$ worst$ t".split()); R.to_csv("results/round168/wick_ticks.csv",index=False); pd.DataFrame(mo,columns="entry stop take spread month n total win".split()).to_csv("results/round168/wick_months.csv",index=False)
pd.set_option("display.width",220,"display.max_rows",300); print(R.groupby(["entry","spread"])["total$"].agg(up=lambda v:(v>0).sum(),of="size",best="max")); print(R[(R.spread==-1)&(R.trend=="both")].to_string()); print(R.sort_values("t",ascending=False).groupby("spread").head(4).to_string()); print(pd.DataFrame(mo)[lambda z:(z[2]==5)&(z[1]!="swing")&(z[3]!=0)].to_string()); print(round(time.time()-t0),"s")
