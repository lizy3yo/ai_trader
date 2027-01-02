import sys,time; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K,order as O
from multiprocessing import Pool
TP=[("take $%d"%(5*x),"tp",x) for x in(1,2,3,4,6,8)]+[("follow, give back $%d"%(5*x),"tr",x) for x in(1,2,3,5)]+[("first candle against","cd",0)]
def one(a):
    tr,sp,stn,lim,(lab,kind,v),t,d,sw,at,cx=a; n=K.SP.index(sp); T,B,A=(np.load(K.TMP/f"{x}.npy",mmap_mode="r") for x in("T",f"B{n}",f"A{n}")); N=len(T); R=[];busy=-1; I=np.searchsorted(T,t); SL=sw if stn=="swing" else at
    for i,s,sl,c,t0 in zip(I,d,SL,cx,t):
        if i>=N-1 or i<=busy or not sl>0: continue
        X,Y=(B,A) if s>0 else (A,B); px=float(Y[i]); E=min(int(np.searchsorted(T,min(T[i]+lim,c) if kind=="cd" else T[i]+lim)),N-1); k=i+1;w=4096;best=-1e9;res=None
        while k<=E:
            b=min(E+1,k+w); g=s*(np.asarray(X[k:b])-px); hs=g<=-sl
            if kind=="tr":
                pk=np.maximum(np.maximum.accumulate(g),best); best=pk[-1]; h2=(pk>=v)&(g<=pk-v)
            elif kind=="tp": h2=g>=v
            else: h2=np.zeros(len(g),bool)
            x1=int(np.argmax(hs)) if hs.any() else 1<<40; x2=int(np.argmax(h2)) if h2.any() else 1<<40
            if min(x1,x2)<1<<40: q=min(x1,x2); res=v if kind=="tp" and x2<x1 else g[q]; k+=q; break
            k=b;w=min(w*3,2000000)
        if res is None: k=E; res=s*(float(X[E])-px)
        R.append(res); busy=k
    g=5*np.array(R); c=np.r_[0,g.cumsum()]; return ("4h" if tr else "both",lab,stn,"35m" if lim<1e8 else "5d",sp,len(g),round(100*(g>0).mean()),round(g[g>0].mean(),1),round(g[g<=0].mean(),1),round(g.mean(),2),round(g.sum()),round((np.maximum.accumulate(c)-c).max()),round(g.min()),round(g.mean()/g.std()*len(g)**.5,1))
if __name__=="__main__":
    t0=time.time(); W.signals=O.mk(8); m,S=K.sig(); s=S[5]; b=m.bars(5,1,(8,13)); e=b["end"]; ix=np.searchsorted(e,s.j.to_numpy()); s["at"]=b["atr"][ix]; up=b["C"]-b["O"]; nb=b["nb"]
    nx={1:np.r_[Z.next_true(up<0),nb],-1:np.r_[Z.next_true(up>0),nb]}; en=np.r_[e,m.n-1]; s["cj"]=[min(en[min(nx[d][i+1],nb)],m.n-1) for i,d in zip(ix,s.d)]
    ms=lambda j:pd.DatetimeIndex(m.t[j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64")
    T,B,A=(np.load(K.TMP/f"{x}.npy",mmap_mode="r") for x in("T","B0","A0")); t=ms(s.j); w=(t>=T[0])&(t<T[-1]); q=s[w].copy(); t=t[w]; near=T[np.minimum(np.searchsorted(T,t),len(T)-1)]-t<60000; q,t=q[near],t[near]; cx=ms(q.cj)
    best=[];I=np.searchsorted(T,t)
    for i,d,x in zip(I,q.d,t): z=np.searchsorted(T,x+2100000); best.append(5*(B[i:z].max()-A[i] if d>0 else B[i]-A[i:z].min()))
    best=np.array(best); print("signals",len(best),"ever up within 35 min:",{v:round(100*(best>=v).mean()) for v in(0.01,5,10,20,30)})
    jobs=[(tr,sp,stn,lim,x,t[k],q.d.to_numpy()[k],q.sl.to_numpy()[k],q["at"].to_numpy()[k],cx[k]) for tr in(0,1) for k in [q.tr.to_numpy()|(tr==0)] for sp in K.SP for stn in("swing","1 ATR") for lim in(2100000,int(5*864e5)) for x in TP]
    with Pool(6) as p: R=pd.DataFrame(p.map(one,jobs,chunksize=3),columns="trend exit stop limit spread n win avgwin avgloss avg$ total$ drop$ worst$ t".split())
    R.to_csv("results/round168/soon_ticks.csv",index=False); pd.set_option("display.width",220,"display.max_rows",300); print(R.groupby("spread")["total$"].agg(up=lambda v:(v>0).sum(),of="size",best="max")); print(R[(R.spread==-1)&(R.trend=="both")&(R.stop=="swing")].to_string()); print("best\n",R.sort_values("t",ascending=False).groupby("spread").head(6).to_string()); print(round(time.time()-t0),"s")
    s=s[m.t[s.j]>=np.datetime64("2017-01-01")]; y=pd.DatetimeIndex(m.t[s.j]).year
    for lab,stn in(("first candle against","swing"),("first candle against","1 ATR")):
        g=[];c=[]
        for j,d,sl,at,cj in zip(s.j,s.d,s.sl,s["at"],s.cj):
            D=sl if stn=="swing" else at
            if not D>0: g.append(np.nan);c.append(0);continue
            p=m.o[j]+(m.sp[j] if d>0 else 0); v,x=m.leg(int(j),p,int(d),p-d*D,int(max(cj,j+1)),p+d*1e6)[:2]; g.append(5*(v-p)*d); c.append(5*(m.sp[j] if d>0 else m.sp[x]))
        r=pd.Series(g,index=y); z=r+np.array(c); print("since 2017",lab,stn,"n",r.notna().sum(),"win",round(100*(r>0).mean()),"XM",round(r.sum()),"0.11",round((z-.55).sum()),"zero",round(z.sum()),r.groupby(level=0).sum().round().to_dict())
