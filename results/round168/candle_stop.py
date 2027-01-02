import sys,time; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K,order as O,soon as Q
from multiprocessing import Pool
EX=Q.TP+[(f"{r} times the risk","rr",r) for r in(1,2,3,5)]+[("only the stop","no",0)]
def one(a):
    tr,sp,stn,lim,(lab,kind,v),t,d,lev,cx=a; n=K.SP.index(sp); T,B,A=(np.load(K.TMP/f"{x}.npy",mmap_mode="r") for x in("T",f"B{n}",f"A{n}")); N=len(T); R=[];SLs=[];busy=-1
    for i,s,L,c in zip(np.searchsorted(T,t),d,lev,cx):
        if i>=N-1 or i<=busy: continue
        X,Y=(B,A) if s>0 else (A,B); px=float(Y[i]); sl=max(s*(px-L),.3); tp=v*sl if kind=="rr" else v; E=min(int(np.searchsorted(T,min(T[i]+lim,c) if kind=="cd" else T[i]+lim)),N-1); k=i+1;w=4096;best=-1e9;res=None
        while k<=E:
            b=min(E+1,k+w); g=s*(np.asarray(X[k:b])-px); hs=g<=-sl
            if kind=="tr": pk=np.maximum(np.maximum.accumulate(g),best); best=pk[-1]; h2=(pk>=v)&(g<=pk-v)
            elif kind in("tp","rr"): h2=g>=tp
            else: h2=np.zeros(len(g),bool)
            x1=int(np.argmax(hs)) if hs.any() else 1<<40; x2=int(np.argmax(h2)) if h2.any() else 1<<40
            if min(x1,x2)<1<<40: q=min(x1,x2); res=tp if kind in("tp","rr") and x2<x1 else g[q]; k+=q; break
            k=b;w=min(w*3,2000000)
        if res is None: k=E; res=s*(float(X[E])-px)
        R.append(res);SLs.append(sl);busy=k
    g=5*np.array(R); c=np.r_[0,g.cumsum()]; return ("4h" if tr else "both",lab,stn,"35m" if lim<1e8 else "5d",sp,len(g),round(100*(g>0).mean()),round(g[g>0].mean(),1),round(g[g<=0].mean(),1),round(g.mean(),2),round(g.sum()),round((np.maximum.accumulate(c)-c).max()),round(g.min()),round(g.mean()/g.std()*len(g)**.5,1),round(5*np.median(SLs),1))
def hist(a):
    lab,rr,J,D,L,CJ,y=a; m=MM; out=[]
    for cost in("XM","0.11"):
        busy=-1;r=[]
        for j,d,lv,cj in zip(J,D,L,CJ):
            if j<=busy: continue
            f=m.o[j]/4100; c=m.sp[j] if cost=="XM" else .11*f; p=m.o[j]; sl=max(d*(p-lv)+c,.3*f); end=min(np.searchsorted(m.t,m.t[j]+5*Z.D1),m.n-1); end=max(int(cj),j+1) if rr==0 else end; x=j;g=None
            while x<end:                                                     # stop first when both fall in one minute
                b=min(end,x+600); lo=(d*((m.l if d>0 else m.h)[x:b]-p))-c; hi=(d*((m.h if d>0 else m.l)[x:b]-p))-c; s=lo<=-sl; q=hi>=rr*sl if rr else np.zeros(b-x,bool); i1=int(np.argmax(s)) if s.any() else 1<<40; i2=int(np.argmax(q)) if q.any() else 1<<40
                if min(i1,i2)<1<<40:
                    if i1<=i2: x+=i1; g=-sl if x==j else min(-sl,d*(m.o[x]-p)-c)
                    else: x+=i2; g=rr*sl
                    break
                x=b
            if g is None: g=d*(m.o[end]-p)-c; x=end
            r.append((y,pd.Timestamp(m.t[j]).month,5*g/f,cost)); busy=x
        out+=r
    return lab,out
MM=None
def init():
    global MM; MM=Z.M("GOLD")
if __name__=="__main__":
    t0=time.time(); W.signals=O.mk(8); m,S=K.sig(); s=S[5]; b=m.bars(5,1,(8,13)); e=b["end"]; ix=np.searchsorted(e,s.j.to_numpy()); up=b["C"]-b["O"]; nb=b["nb"]; nx={1:np.r_[Z.next_true(up<0),nb],-1:np.r_[Z.next_true(up>0),nb]}; en=np.r_[e,m.n-1]; s["cj"]=[min(en[min(nx[d][i+1],nb)],m.n-1) for i,d in zip(ix,s.d)]
    u=s.d.to_numpy()>0; s["WICK"]=np.where(u,b["L"][ix],b["H"][ix]); s["BODY"]=np.where(u,np.minimum(b["O"],b["C"])[ix],np.maximum(b["O"],b["C"])[ix])
    ms=lambda j:pd.DatetimeIndex(m.t[j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64")
    T=np.load(K.TMP/"T.npy",mmap_mode="r"); t=ms(s.j); w=(t>=T[0])&(t<T[-1]); q=s[w].copy(); t=t[w]; near=T[np.minimum(np.searchsorted(T,t),len(T)-1)]-t<60000; q,t=q[near],t[near]; cx=ms(q.cj)
    jobs=[(tr,sp,stn,lim,x,t[k],q.d.to_numpy()[k],q[stn].to_numpy()[k],cx[k]) for tr in(0,1) for k in [q.tr.to_numpy()|(tr==0)] for sp in K.SP for stn in("WICK","BODY") for lim in(2100000,int(5*864e5)) for x in EX]
    with Pool(6) as p: R=pd.DataFrame(p.map(one,jobs,chunksize=3),columns="trend exit stop limit spread n win avgwin avgloss avg$ total$ drop$ worst$ t stop$".split())
    R.to_csv("results/round168/candle_stop_ticks.csv",index=False); pd.set_option("display.width",230,"display.max_rows",300); print(R.groupby("spread")["total$"].agg(up=lambda v:(v>0).sum(),of="size",best="max")); print(R[(R.spread==-1)&(R.trend=="both")&(R.stop=="WICK")&(R.limit=="5d")].to_string()); print("best\n",R.sort_values("t",ascending=False).groupby("spread").head(6).to_string()); print(round(time.time()-t0),"s",flush=True)
    yr=pd.DatetimeIndex(m.t[s.j]).year.to_numpy(); jb=[(lab,rr,*(s[yr==y][c].to_numpy() for c in("j","d","WICK","cj")),y) for lab,rr in(("1R",1),("2R",2),("3R",3),("5R",5),("first candle against",0)) for y in range(2017,2027)]
    with Pool(4,init) as p: H=p.map(hist,jb,chunksize=2)
    D=pd.DataFrame([(l,*r) for l,o in H for r in o],columns=["exit","y","mth","g","cost"]); D.to_pickle("results/round168/candle_stop_hist.pkl")
    for (l,c),z in D.groupby(["exit","cost"]): print("since 2017",l,c,"n",len(z),"win",round(100*(z.g>0).mean()),"total",round(z.g.sum()),"avg",round(z.g.mean(),2),"t",round(z.g.mean()/z.g.std()*len(z)**.5,1),z.groupby("y").g.sum().round().astype(int).to_dict())
    print(round(time.time()-t0),"s")
