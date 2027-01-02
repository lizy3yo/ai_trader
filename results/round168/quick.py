import sys,time,tempfile,glob; from pathlib import Path; sys.path.insert(0,"tools"); import numpy as np,pandas as pd; from multiprocessing import Pool
import round162 as Z,round165 as Q,round168 as W
TMP=Path(tempfile.gettempdir())/"round168"; SP=(-1.,.11,0.)
def sig():
    m=Z.M("GOLD"); B4=Z.trend(m); S={}; off=None
    for tf in (5,1):
        b=m.bars(tf,1,(8,13)); k4=np.searchsorted(B4["end"],b["end"],"right")-1; R=[]
        for d in (1,-1):
            s,_=W.signals(b,d); i=np.flatnonzero(s&(np.arange(b["nb"])>260)&(b["end"]<m.n-1)&(b["atr"]>0)); near=b["L"] if d>0 else -b["H"]; lo=np.flatnonzero(W.swings(near)); st=np.full(len(i),np.nan); q=np.searchsorted(lo,i,"right")-1
            for n,(x,k) in enumerate(zip(i,q)):
                raw=m.o[b["end"][x]]*d
                for z in range(k,max(k-20,-1),-1):
                    v=near[lo[z]-3]
                    if v<raw: st[n]=max(raw-v+.1*b["atr"][x],.5*b["atr"][x]); break
            j=b["end"][i]; R.append(pd.DataFrame(dict(j=j,d=d,sl=st,tr=B4["side"][k4[i]]==d)))
        S[tf]=pd.concat(R).sort_values("j").reset_index(drop=True)
    # exact clock of each candle end, broker time (file time), for the ticks
    return m,S
def tick(a):
    tf,tr,sp,(lab,tm,tp,sm),t,d,sl=a; n=SP.index(sp); T,B,A=(np.load(TMP/f"{x}.npy",mmap_mode="r") for x in("T",f"B{n}",f"A{n}")); j=np.searchsorted(T,t); R=[];busy=-1;N=len(T)
    for i,s,w in zip(j,d,sl):
        if i>=N-1 or i<=busy: continue
        X,Y=(B,A) if s>0 else (A,B); px=float(Y[i]); e=min(int(np.searchsorted(T,T[i]+tm)),N-1); k,o=e,-1
        if tp<1e8:
            stop=w if sm==0 else tp*sm
            if not stop>0: continue
            k,o=Q.first(X,Y,i+1,max(e,i+1),s*px+tp,s*px-stop,-1e18,s); k=e if o<0 else k
        k=max(k,i+1); R.append((T[i],T[k]-T[i],tp if o==0 else s*(float(X[k])-px))); busy=k
    r=np.array(R); g=5*r[:,2]; c=np.r_[0,g.cumsum()]
    return (f"{tf}m","4h" if tr else "both",lab,sp,len(g),round(100*(g>0).mean()),round(g.mean(),2),round(g.sum()),round((np.maximum.accumulate(c)-c).max()),round(g.min()),round(g.mean()/g.std()*len(g)**.5,1),round(np.median(r[:,1])/6e4,1))
EX=[(f"out after {x//60 if x>=60 else x}{'m' if x>=60 else 's'}",x*1000,1e9,1) for x in(30,60,120,180,300)]+[(f"+${p} / {n}",int(5*864e5),p,k) for p in(.5,1.,1.5,2.5) for n,k in(("same stop",1),("3x stop",3),("swing stop",0))]
if __name__=="__main__":
    t0=time.time(); TMP.mkdir(exist_ok=True); m,S=sig(); f=sorted(glob.glob("data/ticks/gold_*.npz")); z=[np.load(x) for x in f]; T,B,A=(np.concatenate([q[k] for q in z]) for k in("time_msc","bid","ask")); ok=(B>0)&(A>=B); T,B,A=T[ok],B[ok],A[ok]; M=(A+B)/2; np.save(TMP/"T.npy",T)
    for n,s in enumerate(SP): np.save(TMP/f"B{n}.npy",B if s<0 else M-s/2); np.save(TMP/f"A{n}.npy",A if s<0 else M+s/2)
    print("ticks",len(T),pd.Timestamp(T[0],unit="ms"),pd.Timestamp(T[-1],unit="ms"),"spread",round(np.median(A-B),2)); jobs=[]
    for tf,s in S.items():
        ny=pd.DatetimeIndex(m.t[s.j]); br=(ny.tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT").tz_convert("Europe/Athens").tz_localize(None)); t=br.to_numpy().astype("datetime64[ms]").astype("int64"); w=(t>=T[0])&(t<T[-1])
        q=s[w]; t=t[w]; near=T[np.minimum(np.searchsorted(T,t),len(T)-1)]-t<60000; q,t=q[near],t[near]; print(tf,"m signals in tick period",len(q), "price check",round(np.median(np.abs(B[np.searchsorted(T,t)]-m.o[q.j])),3))
        for tr in(0,1):
            k=q.tr.to_numpy()|(tr==0)
            for sp in SP:
                for x in EX: jobs.append((tf,tr,sp,x,t[k],q.d.to_numpy()[k],q.sl.to_numpy()[k]))
    hist=[]; V={}
    for tf,s in S.items():
        s=s[m.t[s.j]>=np.datetime64("2017-01-01")]
        for tr in(0,1):
            q=s[s.tr] if tr else s; j=q.j.to_numpy(); d=q.d.to_numpy()
            for h in(1,2,3,5):
                x=np.minimum(j+h,m.n-1); okk=(m.t[x]-m.t[j])<=np.timedelta64(h+2,"m"); jj,xx,dd=j[okk],x[okk],d[okk]; keep=np.r_[True,jj[1:]>=xx[:-1]]; jj,xx,dd=jj[keep],xx[keep],dd[keep]; g=5*dd*(m.o[xx]-m.o[jj]); y=pd.DatetimeIndex(m.t[jj])
                for nm,c in(("XM",5*np.where(dd>0,m.sp[jj],m.sp[xx])),("0.11",.55),("0",0.)):
                    r=g-c; p=[round(r[(y.year>=a)&(y.year<=b)].sum()) for a,b in((2017,2022),(2023,2024),(2025,2026))]; hist.append((f"{tf}m","4h" if tr else "both",h,nm,len(r),round(100*(r>0).mean()),round(r.mean(),2),round(r.sum()),*p,round(r.mean()/r.std()*len(r)**.5,1)))
                    if tf==5 and h==1 and not tr and nm!="0": V[nm]=(pd.Series(r).groupby([y.year,y.month]).agg(["sum","size"]),r)
    H=pd.DataFrame(hist,columns="tf trend hold_min cost n win avg$ total$ p17 p23 p25 t".split()); H.to_csv("results/round168/quick_history.csv",index=False)
    with Pool(6) as p: R=pd.DataFrame(p.map(tick,jobs,chunksize=2),columns="tf trend exit spread n win avg$ total$ drop$ worst$ t held_min".split())
    R.to_csv("results/round168/quick_ticks.csv",index=False); pd.set_option("display.width",220,"display.max_rows",300)
    print(R[(R.tf=="5m")&(R.trend=="both")].to_string()); print(R.groupby("spread")["total$"].agg(up=lambda v:(v>0).sum(),of="size",best="max")); print("best t\n",R.sort_values("t",ascending=False).groupby("spread").head(5).to_string()); print(H[H.cost!="0"].to_string()); print(H[H.cost=="0"].to_string())
    for k,(g,r) in V.items(): print(k,"|".join(";".join(f"{round(g['sum'][y,mm])},{g['size'][y,mm]}" if (y,mm) in g.index else "" for mm in range(1,13)) for y in range(2017,2027)),"win",round(100*(r>0).mean()),"tot",round(r.sum()))
    print(round(time.time()-t0),"s")
