import sys; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K
from multiprocessing import Pool
def mk(f):
    def s(b,d):
        a,m,g=(Z.ema(b["C"],k)*d for k in(f,13,21)); on=(a>m)&(m>g); return np.r_[False,on[1:]&~on[:-1]],(a<m)&(m<g)
    return s
if __name__=="__main__":
    T=np.load(K.TMP/"T.npy"); B=np.load(K.TMP/"B0.npy",mmap_mode="r"); pd.set_option("display.width",220,"display.max_rows",300); jobs=[];tag=[];H=[];V=None
    for f in(8,7):
        W.signals=mk(f); m,S=K.sig()
        for tf,s in S.items():
            t=pd.DatetimeIndex(m.t[s.j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None).to_numpy().astype("datetime64[ms]").astype("int64"); w=(t>=T[0])&(t<T[-1]); q,t=s[w],t[w]; near=T[np.minimum(np.searchsorted(T,t),len(T)-1)]-t<60000; q,t=q[near],t[near]
            for tr in(0,1):
                k=q.tr.to_numpy()|(tr==0)
                for sp in K.SP:
                    for x in K.EX: jobs.append((tf,tr,sp,x,t[k],q.d.to_numpy()[k],q.sl.to_numpy()[k])); tag.append(f)
            if tf==5:
                z=s[m.t[s.j]>=np.datetime64("2017-01-01")]; j=z.j.to_numpy(); d=z.d.to_numpy()
                for h in(1,5):
                    x=np.minimum(j+h,m.n-1); o=(m.t[x]-m.t[j])<=np.timedelta64(h+2,"m"); g=5*d[o]*(m.o[x[o]]-m.o[j[o]]); c=5*np.where(d[o]>0,m.sp[j[o]],m.sp[x[o]]); H.append((f,h,o.sum(),round((g-c).sum()),round((g-.55).sum()),round(g.sum()),round(100*(g>0).mean())))
    with Pool(6) as p: R=pd.DataFrame(p.map(K.tick,jobs,chunksize=2),columns="tf trend exit spread n win avg$ total$ drop$ worst$ t held_min".split())
    R.insert(0,"fast",tag); R.to_csv("results/round168/order_ticks.csv",index=False); print(R[(R.tf=="5m")&(R.trend=="both")&(R.spread==-1)].to_string()); print(R.groupby(["fast","spread"])["total$"].agg(up=lambda v:(v>0).sum(),of="size",best="max")); print("best\n",R[R.spread!=0].sort_values("t",ascending=False).head(6).to_string()); print("since 2017: fast,hold,n,XM,0.11,zero,win% no cost",*H,sep="\n")
