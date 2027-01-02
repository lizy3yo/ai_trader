import sys,time,json; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K,green_hold as G,order as O
from multiprocessing import Pool
CUT=[("stop $%d"%v,v,0,0) for v in(4,6,8,10,15)]+[("out if not up after %s"%n,0,s,0) for n,s in(("30s",30000),("1m",60000),("2m",120000))]+[("edge, then break-even",0,0,1),("$10, then break-even",10,0,1)]
TP=(5,10,15,20,30,"follow 5")
def run(a):
    en,sp,(lab,fx,tc,be),t,d,ed,tr,mon=a; n=K.SP.index(sp); T,B,A=(np.load(K.TMP/f"{x}.npy",mmap_mode="r") for x in("T",f"B{n}",f"A{n}")); I=np.searchsorted(T,t); Ez=np.searchsorted(T,t+2100000); R=[]; big=1<<40
    f=lambda h:int(np.argmax(h)) if h.any() else big
    keys=[(k,x) for k in(0,1) for x in TP]; busy={k:-1 for k in keys}; out={k:[] for k in keys}
    for i,z,s,e,w,mo in zip(I,Ez,d,ed,tr,mon):
        if z<=i+1: continue
        px=float(A[i] if s>0 else B[i]); g=5*s*(np.asarray((B if s>0 else A)[i+1:z+1])-px); sl=fx if fx else 5*max(s*(px-e),.3); st=f(g<=-sl)
        if be:
            u=f(g>=5)
            if u<st: v=f(g[u:]<=0); st=u+v if v<big else big
        if tc:
            q=int(np.searchsorted(T[i+1:z+1],T[i]+tc))
            if q<min(st,len(g)) and g[q]<=0: st=q
        for k in keys:
            if (k[0] and not w) or i<=busy[k]: continue
            if k[1]=="follow 5": m=np.maximum.accumulate(g); c=f((m>=5)&(g<=m-5)); tp=None
            else: c=f(g>=k[1]); tp=k[1]
            if c<st: r=tp if tp else g[c]; y=c
            elif st<big: r=g[st]; y=st
            else: r=g[-1]; y=len(g)-1
            busy[k]=i+1+y; out[k].append((mo,float(r)))
    for k,v in out.items():
        g=np.array([x[1] for x in v]); c=np.r_[0,g.cumsum()]; mm=pd.DataFrame(v,columns=["m","g"]).groupby("m").g.agg(["size","sum"]).round().astype(int); R.append((en,"4h" if k[0] else "both",lab,k[1],sp,len(g),round(100*(g>0).mean()),round(g[g>0].mean(),1),round(g[g<=0].mean(),1),round(g.mean(),2),round(g.sum()),round((np.maximum.accumulate(c)-c).max()),round(g.min()),round(g.mean()/g.std()*len(g)**.5,1),json.dumps({a:[int(b["size"]),int(b["sum"])] for a,b in mm.iterrows()})))
    return R
if __name__=="__main__":
    t0=time.time(); T=np.load(K.TMP/"T.npy",mmap_mode="r"); J=[]
    for en,fn in(("GREEN",G.green),("ORDER",O.mk(8))):
        W.signals=fn; m,S=K.sig(); s=S[5]; b=m.bars(5,1,(8,13)); ix=np.searchsorted(b["end"],s.j.to_numpy()); ed=np.where(s.d>0,b["L"][ix],b["H"][ix])
        L=pd.DatetimeIndex(m.t[s.j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT"); t=L.tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64"); w=(t>=T[0])&(t<T[-1]); w[w]&=T[np.searchsorted(T,t[w])]-t[w]<60000
        for sp in K.SP:
            for c in CUT: J.append((en,sp,c,t[w],s.d.to_numpy()[w],ed[w],s.tr.to_numpy()[w],L.tz_convert("Asia/Manila").strftime("%m").to_numpy()[w]))
    with Pool(6) as p: R=pd.DataFrame(sum(p.map(run,J,chunksize=1),[]),columns="entry trend cut take spread n win avgwin avgloss avg$ total$ drop$ worst$ t months".split())
    R.to_csv("results/round168/small_loss_ticks.csv",index=False); pd.set_option("display.width",230,"display.max_rows",300); V=R.drop(columns="months"); print(V.groupby("spread")["total$"].agg(up=lambda v:(v>0).sum(),of="size",best="max")); x=V[(V.trend=="both")&(V.entry=="GREEN")]; print(x[(x.spread==-1)].to_string()); print(x[x.spread==0].pivot(index="cut",columns="take",values="total$").to_string()); print(V.sort_values("t",ascending=False).groupby("spread").head(8).to_string()); print(round(time.time()-t0),"s")
