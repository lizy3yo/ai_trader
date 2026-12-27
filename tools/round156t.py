"""Round 156: the shifted-candle test on the rules already in use. python tools/round156t.py zone|cross"""
import sys; from pathlib import Path
MODE=sys.argv[1]; sys.path.insert(0,str(Path(__file__).resolve().parent)); sys.argv=["x","none"]
import numpy as np, pandas as pd
import round156x_lib as X
import round143 as R
G,U=X.G,X.U; W=U.World("GOLD"); m,B4=W.m,W.B4; A=U.A
def shifted(mn,sh,need):
    key=((m.t+np.timedelta64(7*60-sh,"m")).astype("datetime64[m]").astype("int64")//mn); cut=np.flatnonzero(np.r_[True,key[1:]!=key[:-1]]); end=np.r_[cut[1:],m.n]
    H,L,C=np.maximum.reduceat(m.h,cut),np.minimum.reduceat(m.l,cut),m.c[end-1]; k=(end-cut)>=need; cut,end,H,L,C=cut[k],end[k],H[k],L[k],C[k]; pc=np.r_[np.nan,C[:-1]]
    return dict(cut=cut,end=end,H=H,L=L,C=C,nb=len(C),atr=pd.Series(np.fmax(H,pc)-np.fmin(L,pc)).rolling(14).mean().to_numpy(),E={n:A.ema(C,n) for n in U.EMAS})
if MODE=="zone":
    base=W.low("15m"); print({k:np.shape(v) for k,v in base.items() if k!="E"})
    class P:
        pass
    for sh in (0,3,5,8,10,13):
        b=shifted(15,sh,5); b["k4"]=np.maximum(np.searchsorted(B4["end"],b["end"],"right")-1,0); b["ok"]=np.isfinite(b["atr"])&(np.arange(b["nb"])>200)&(b["k4"]>200)
        w=P(); w.m,w.B4,w.low=m,B4,(lambda tf,b=b:b)
        T=R.run(w,"15m"); T=T[T.OLD].rename(columns=dict(x="x5")); dist=None
        T["r5"]=T.r/33; X.line(f"20/50 15m, start +{sh}",T,5)
else:
    E4=np.where((B4["C"]>B4["E"][200])&(B4["E"][20]>B4["E"][50]),1,np.where((B4["C"]<B4["E"][200])&(B4["E"][20]<B4["E"][50]),-1,0)); G.TG=(1.5,)
    for sh in (0,10,15,20,30,40,45,50):
        b=shifted(60,sh,20); up=b["E"][20]>b["E"][50]; x=np.flatnonzero(up[1:]!=up[:-1])+1; rows=[]
        for i in x[(x>200)&(x<b["nb"]-2)]:
            j=int(b["end"][i]); d=1 if up[i] else -1; k=np.searchsorted(B4["end"],j,"right")-1; h=pd.Timestamp(m.t[j-1]).hour
            if k<200 or E4[k]!=d or not (h>=16 or h<11) or j>m.n-3: continue
            px=m.o[j]+(m.sp[j] if d>0 else 0); dist=3*b["atr"][i]; r,e=G.multi(m,j,px,d,dist,int(np.searchsorted(m.t,m.t[j]+np.timedelta64(30,"D"))))[1.5]; rows.append((j,m.t[j],d,r-.07/dist,e))
        X.line(f"crossover 1h, start +{sh}",pd.DataFrame(rows,columns=["j","t","d","r1.5","x1.5"]),1.5)
