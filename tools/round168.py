"""Round 168: HowToTrade 8/13/21 video, exact rules. Plan: results/ROUND168_PLAN.md    python tools/round168.py"""
import pickle,sys,time
from multiprocessing import Pool
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent))
import round162 as Z
OUT=Z.ROOT/"results/round168"; EX=("1R","1.5R","2R","3R","5R","TOP","BACK"); TF={"5m":5,"15m":15,"1h":60,"4h":240}
SYM=["GOLD","EURUSD","GBPUSD","AUDUSD","NZDUSD","USDCAD","USDCHF","USDJPY","BTCUSD","ETHUSD","US100Cash","US500Cash"]

def swings(x,k=3):
    """index of the last confirmed swing low at each bar (k bars higher on both sides, known k bars later); -1 if none"""
    n=len(x); r=pd.Series(x).rolling(2*k+1).min().to_numpy(); v=np.zeros(n,bool); v[2*k:]=x[k:n-k]==r[2*k:]
    return v

def signals(b,d):
    a,m,g=(Z.ema(b["C"],k)*d for k in (8,13,21)); on=(a>m)&(a>g); off=(a<m)&(a<g)
    return np.r_[False,on[1:]&~on[:-1]],off

def run(a):
    sym,tf0,costs=a; m=Z.M(sym); base=m.sp.copy(); SP={k:base*k for k in costs}; B4=Z.trend(m); rows=[]
    for tf,mi in ((tf0,TF[tf0]),):
        b=m.bars(mi,1,(8,13)); nb=b["nb"]; n=np.arange(nb); k4=np.searchsorted(B4["end"],b["end"],"right")-1
        okk=(n>=260)&(k4>=0)&(b["atr"]>0)&(b["end"]<m.n-1)&(n<nb-1)&(m.t[np.minimum(b["end"],m.n-1)]>=np.datetime64("2017-01-01"))
        for d in (1,-1):
            sig,off=signals(b,d); I=np.flatnonzero(okk&sig); near,far=(b["L"],b["H"]) if d>0 else (-b["H"],-b["L"])
            lo=np.flatnonzero(swings(near)); hi=np.flatnonzero(swings(-far)); nx=np.r_[Z.next_true(off),nb]; be=np.r_[b["end"],m.n-1]
            for i in I:
                j=b["end"][i]; raw=m.o[j]*d; at=b["atr"][i]; q=np.searchsorted(lo,i,"right")-1; sl=None
                for z in range(q,max(q-20,-1),-1):                      # confirmed swings only (rows are marked when known)
                    v=near[lo[z]-3]
                    if v<raw: sl=v-.1*at; break
                if sl is None: continue
                q=np.searchsorted(hi,i,"right")-1; top=far[hi[q]-3] if q>=0 else np.nan
                end=min(np.searchsorted(m.t,m.t[j]+30*Z.D1),m.n-1); eb=max(min(end,be[nx[i+1]]),j+1)
                r=dict(sym=sym,tf=tf,d=d,i=i,j=j,t=m.t[j],trend=B4["side"][k4[i]]==d,px=m.o[j])
                for sx in costs:
                    nm={1.:"",1.5:"h",0.:"z"}[sx]
                    sp=base[j]*sx; p=m.o[j]+(sp if d>0 else 0); D=max(p*d-sl,.5*at); m.sp=SP[sx]
                    if nm=="": r["dist"]=D
                    for e in EX:
                        R=1e6 if e=="BACK" else float(e[:-1]) if e!="TOP" else ((top-p*d)/D if top-p*d>=.5*D else 2.)
                        val,x=m.leg(int(j),p,d,p-d*D,int(eb if e=="BACK" else max(end,j+1)),p+d*R*D)[:2]
                        c=0 if nm=="z" else (m.cum[m.rk[x]]-m.cum[m.rk[j]])*(m.lng if d>0 else m.sht)*p/m.ref-(.07 if sym=="GOLD" else 0)
                        r[nm+e]=((val-p)*d+c)/D; 
                        if nm=="": r["x"+e]=x
                rows.append(r)
    T=pd.DataFrame(rows); T.to_pickle(OUT/f"{sym}_{tf0}{'_h' if 1.5 in costs else ''}.pkl"); return sym,tf0,len(T)

if __name__=="__main__":
    t0=time.time(); OUT.mkdir(exist_ok=True)
    sy=sys.argv[1].split(",") if len(sys.argv)>1 else SYM; tfs=sys.argv[2].split(",") if len(sys.argv)>2 else list(TF); costs=(1.,1.5) if "h" in sys.argv[3:] else (1.,0.)
    with Pool(4) as p:
        for r in p.imap_unordered(run,[(a,f,costs) for f in tfs for a in sy],chunksize=1): print(*r,round(time.time()-t0),"s",flush=True)
