"""Round 165: quick exits after the 8/13/21 cross on gold, on real ticks. Plan: results/ROUND165_PLAN.md"""
import glob,sys,tempfile,time
from multiprocessing import Pool
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/"results/round165"
E=lambda x,n:x.ewm(span=n,adjust=False).mean()
def signals():
    d=pd.read_csv(ROOT/"data/m1/gold_m1.csv",usecols=["time","open","high","low","close"]); d.index=pd.to_datetime(d.time,format="%Y-%m-%d %H:%M:%S"); d=d[~d.index.duplicated()]
    h=d.close.resample("4h").last().dropna(); s4=np.sign(h-E(h,200)); s4.index=s4.index+pd.Timedelta("4h"); out={}
    for tf in (1,5):
        c=d.close if tf==1 else d.close.resample("5min").last().dropna(); a,m,g=(E(c,k) for k in (8,13,21)); end=c.index+pd.Timedelta(minutes=tf)
        side=s4.reindex(end,method="ffill").to_numpy()
        for e,v in (("A",np.sign(a-m)),("B",np.where((a>m)&(m>g),1,np.where((a<m)&(m<g),-1,0)))):
            v=np.asarray(v,float); new=np.r_[False,(v[1:]!=v[:-1])]&(v!=0)&(np.arange(len(v))>5000)
            for tr in (1,0):
                k=new&((side==v) if tr else True); out[e,tf,tr]=(end[k].to_numpy().astype("datetime64[ms]").astype("int64"),v[k])
    return d,out
TMP=Path(tempfile.gettempdir())/"round165"; SP=(-1.,.2,0.)
def data(sp):
    n=SP.index(sp); return [np.load(TMP/f"{x}.npy",mmap_mode="r") for x in ("T",f"B{n}",f"A{n}")]
def first(X,Y,k,n,hi,lo,add,d):
    """first tick from k: d*X >= hi (0), d*X <= lo (1), d*Y <= add (2); ties: the loss first"""
    a,w=k,512
    while a<n:
        b=min(n,a+w); x=d*X[a:b]; h=[x>=hi,x<=lo,d*Y[a:b]<=add]; z=[int(np.argmax(v)) if v.any() else 1<<40 for v in h]; m=min(z)
        if m<1<<40: return a+m,(1 if z[1]==m else 0 if z[0]==m else 2)
        a,w=b,min(w*3,2000000)
    return n,-1
def scalp(T,B,A,j,s,tmax,tp,sl):
    """profit in $ per ounce, one trade at a time"""
    n=len(T); R=[];U=[];I=[];busy=-1; ends=np.searchsorted(T,T[np.minimum(j,n-1)]+tmax)
    for i,d,e in zip(j,s,ends):
        if i>=n-1 or i<=busy: continue
        X,Y=(B,A) if d>0 else (A,B); px=float(Y[i]); e=min(int(e),n-1)
        k,w=first(X,Y,i+1,max(e,i+1),d*px+tp,d*px-sl,-1e18,d) if tp<1e8 else (e,-1)
        k=e if w<0 else k; k=max(k,i+1); v=tp if w==0 else d*(float(X[k])-px); R.append(v);U.append(T[k]-T[i]);I.append(i);busy=k
    return np.array(R),np.array(U),np.array(I)
def account(T,B,A,j,s,grow,add,goal,q):
    """$10 until goal (1), broke (-1) or data end (0)"""
    bal=10.;n=len(T);tr=0;k=-1;f0=j[q]
    for i,d in zip(j[q:],s[q:]):
        if i<=k or i>=n-1: continue
        X,Y=(B,A) if d>0 else (A,B); each=(max(.01,np.floor(bal*.0007/3*100)/100) if grow else .05)*100; legs=1 if add or (grow and bal*.0007<.03) else 3
        px=float(Y[i]);oz=each*legs;c=px*oz;N=legs;k=i
        while True:
            k,w=first(X,Y,k,n,d*c/oz+1.5,d*c/oz-bal/oz,d*px-.35 if add and N<4 else -1e18,d)
            if w<0: return 0,tr,0.
            if w==1: return -1,tr+1,(T[k]-T[f0])/864e5
            if w==0: bal+=1.5*oz;tr+=1;break
            px=float(Y[k]);c+=px*each;oz+=each;N+=1
        if bal>=goal: return 1,tr,(T[k]-T[f0])/864e5
    return 0,tr,0.
EX=[(f"{x}s" if x<60 else f"{x//60}m",x*1000,1e9,1e9) for x in (30,60,180,300,900)]+[(f"+${p} / {n}",int(5*864e5),p,p*m) for p in (.5,1.,1.5,2.5,3.5) for n,m in (("same stop",1),("3x stop",3),("no stop",1e9))]
def job(a):
    kind,k,j,s,sp,x=a; T,B,A=data(sp)
    if kind=="acc":
        g,ad=x; st=np.unique(np.linspace(0,int(len(j)*.8),200).astype(int)); z=np.array([account(T,B,A,j,s,g,ad,266.59,int(q)) for q in st]); l=z[z[:,0]==-1]
        return (*k,"growing" if g else "0.05 lots","adding" if ad else "3 at once",sp,len(z),round(100*(z[:,0]==1).mean(),1),round(100*(z[:,0]==-1).mean(),1),np.median(l[:,1]) if len(l) else np.nan,round(np.median(l[:,2])*24,2) if len(l) else np.nan)
    lab,tm,tp,sl=x; g,u,i=scalp(T,B,A,j,s,tm,tp,sl); eq=np.r_[0,g.cumsum()]
    return (*k,lab,sp,len(g),round(100*(g>0).mean()),round(5*g.mean(),2),round(5*g.sum()),round(5*(np.maximum.accumulate(eq)-eq).max()),round(5*g.min(),1),round(g.mean()/g.std()*len(g)**.5,1),round(np.median(u)/6e4,1))
if __name__=="__main__":
    OUT.mkdir(exist_ok=True);TMP.mkdir(exist_ok=True);t0=time.time();d,S=signals();f=sorted(glob.glob(str(ROOT/"data/ticks/gold_*.npz")))
    Z=[np.load(x) for x in f];T=np.concatenate([z["time_msc"] for z in Z]);B=np.concatenate([z["bid"] for z in Z]);A=np.concatenate([z["ask"] for z in Z]);ok=(B>0)&(A>=B);T,B,A=T[ok],B[ok],A[ok]
    print("ticks",len(T),pd.Timestamp(T[0],unit="ms"),pd.Timestamp(T[-1],unit="ms"),"sorted",(np.diff(T)>=0).all(),"median spread",round(np.median(A-B),2))
    np.save(TMP/"T.npy",T);M=(A+B)/2
    for n,sp in enumerate(SP): np.save(TMP/f"B{n}.npy",B if sp<0 else M-sp/2);np.save(TMP/f"A{n}.npy",A if sp<0 else M+sp/2)
    J={}
    for k,(t,s) in S.items():
        w=(t>=T[0])&(t<T[-1]);t,s=t[w],s[w].astype(int);j=np.searchsorted(T,t);near=T[np.minimum(j,len(T)-1)]-t<60000;J[k]=(j[near],s[near])
    print({k:len(v[0]) for k,v in J.items()},round(time.time()-t0),"s",flush=True); del Z,M,B,A
    todo=[("tick",k,*J[k],sp,x) for k in J for sp in SP for x in EX]+[("acc",k,*J[k],sp,(g,a)) for k in J if k[0]=="A" for sp in SP for g in (0,1) for a in (0,1)]
    with Pool(8) as p: O=p.map(job,todo,chunksize=2)
    n=len(J)*len(SP)*len(EX);pd.set_option("display.width",220,"display.max_rows",500)
    R=pd.DataFrame(O[:n],columns="entry tf trend exit spread n win% avg$ total$ drop$ worst$ t min".split());R.to_csv(OUT/"ticks.csv",index=False)
    C=pd.DataFrame(O[n:],columns="entry tf trend lots how spread n goal% broke% baskets_to_broke hours_to_broke".split());C.to_csv(OUT/"account.csv",index=False)
    for sp in SP:
        q=R[R.spread==sp];print("\nspread","XM real" if sp<0 else sp,"make money",(q["total$"]>0).sum(),"of",len(q));print(q.sort_values("t",ascending=False).head(6).to_string())
        if sp<.15: print(q[(q.entry=="A")&(q.trend==1)].drop(columns=["spread","entry","trend"]).to_string())
    print(C.to_string());print(round(time.time()-t0),"s")
