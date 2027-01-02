import sys,time; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K,soon as Q,candle_stop as C
from multiprocessing import Pool
def green(b,d):
    a,m,g=(Z.ema(b["C"],k)*d for k in(8,13,21)); c=b["C"]*d; on=(a>m)&(a>g); hit=on&(c>b["O"]*d)&(c>a)&(c>m)&(c>g)
    run=np.cumsum(np.r_[True,on[1:]&~on[:-1]]); h=np.flatnonzero(hit); o=np.zeros(len(on),bool); o[h[np.r_[True,run[h][1:]!=run[h][:-1]]]]=True; return o,(a<m)&(a<g)
if __name__=="__main__":
    t0=time.time(); W.signals=green; m,S=K.sig(); s=S[5]; b=m.bars(5,1,(8,13)); e=b["end"]; ix=np.searchsorted(e,s.j.to_numpy()); up=b["C"]-b["O"]; nb=b["nb"]; nx={1:np.r_[Z.next_true(up<0),nb],-1:np.r_[Z.next_true(up>0),nb]}; en=np.r_[e,m.n-1]; s["cj"]=[min(en[min(nx[d][i+1],nb)],m.n-1) for i,d in zip(ix,s.d)]; s["edge"]=np.where(s.d>0,b["L"][ix],b["H"][ix])
    ms=lambda j:pd.DatetimeIndex(m.t[j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64")
    T,B,A=(np.load(K.TMP/f"{x}.npy",mmap_mode="r") for x in("T","B0","A0")); t=ms(s.j); w=(t>=T[0])&(t<T[-1]); q=s[w].copy(); t=t[w]; near=T[np.minimum(np.searchsorted(T,t),len(T)-1)]-t<60000; q,t=q[near],t[near]; cx=ms(q.cj)
    pk=[];pb=[]
    for i,d,x,ed in zip(np.searchsorted(T,t),q.d,t,q.edge):
        z=max(np.searchsorted(T,x+2100000),i+2); px=A[i] if d>0 else B[i]; g=d*((B if d>0 else A)[i+1:z]-px); h=g<=-max(d*(px-ed),.3); a=int(np.argmax(h)) if h.any() else len(g); pk.append(5*g.max()); pb.append(5*g[:a].max() if a else -9)
    for n,v in(("ever up within 35 min",pk),("before the edge stop",pb)): print(n,len(v),{x:round(100*(np.array(v)>=x).mean()) for x in(.01,5,10,20,30)})
    J1=[];J2=[]
    for tr in(0,1):
        k=q.tr.to_numpy()|(tr==0)
        for sp in K.SP:
            for lim in(2100000,int(5*864e5)):
                for x in Q.TP: J1.append((tr,sp,"swing",lim,x,t[k],q.d.to_numpy()[k],q.sl.to_numpy()[k],q.sl.to_numpy()[k],cx[k])); J2.append((tr,sp,"edge",lim,x,t[k],q.d.to_numpy()[k],q.edge.to_numpy()[k],cx[k]))
    with Pool(6) as p: r=p.map(Q.one,J1,chunksize=3)+[x[:14] for x in p.map(C.one,J2,chunksize=3)]
    R=pd.DataFrame(r,columns="trend exit stop limit spread n win avgwin avgloss avg$ total$ drop$ worst$ t".split()); R.to_csv("results/round168/green_hold_ticks.csv",index=False); pd.set_option("display.width",220,"display.max_rows",300)
    print(R.groupby("spread")["total$"].agg(up=lambda v:(v>0).sum(),of="size",best="max")); print(R[(R.spread==-1)&(R.trend=="both")&(R.limit=="5d")].to_string()); print(R.sort_values("t",ascending=False).groupby("spread").head(6).to_string()); print(round(time.time()-t0),"s")
