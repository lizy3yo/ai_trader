"""Round 156 lead: 1h candles that start at another minute, by-hand hours, late entry, months, other bots."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); sys.argv=["x","none"]
import numpy as np, pandas as pd, pickle
import round156x_lib as X
G,U=X.G,X.U; m=(W:=U.World("GOLD")).m
for sh in (0,10,15,20,30,40,45,50):
    key=((m.t+np.timedelta64(7*60-sh,"m")).astype("datetime64[m]").astype("int64")//60); cut=np.flatnonzero(np.r_[True,key[1:]!=key[:-1]]); end=np.r_[cut[1:],m.n]
    H,L,C=np.maximum.reduceat(m.h,cut),np.minimum.reduceat(m.l,cut),m.c[end-1]; k=(end-cut)>=20; cut,end,H,L,C=cut[k],end[k],H[k],L[k],C[k]; pc=np.r_[np.nan,C[:-1]]
    b=dict(cut=cut,end=end,H=H,L=L,C=C,nb=len(C),atr=pd.Series(np.fmax(H,pc)-np.fmin(L,pc)).rolling(14).mean().to_numpy()); X.line(f"candles start at :{sh:02d}",X.signals(m,b,60),1)
T=pickle.load(open(G.OUT/"lead.pkl","rb")); ph=(pd.DatetimeIndex(T.t)+pd.Timedelta(hours=12)).hour   # summer clock
for nm,z in (("entry 7am-11pm Manila",(ph>=6)&(ph<=22)),("entry 11pm-6am Manila",(ph>22)|(ph<6)),("20/50 hours, 3-10 NY",(pd.DatetimeIndex(T.t).hour>=3)&(pd.DatetimeIndex(T.t).hour<10))): X.line(nm,T[z],1)
G.TG=(1,)
for late in (5,30,60):
    r=[]
    for _,q in T.iterrows():
        j=int(np.searchsorted(m.t,np.datetime64(q.t)+np.timedelta64(late,"m"))); px=m.o[j]+(m.sp[j] if q.d>0 else 0); st=q.px-q.d*q.dist; dist=(px-st)*q.d
        r.append((np.nan,j) if dist<.3*q.dist or dist>1.7*q.dist else (lambda a:(a[0]-.07/dist,a[1]))(G.multi(m,j,px,int(q.d),dist,int(np.searchsorted(m.t,m.t[j]+np.timedelta64(30,"D"))))[1]))
    Z=T.assign(r1=[a for a,_ in r],x1=[b for _,b in r]).dropna(subset=["r1"]); X.line(f"entered {late} min late",Z,1)
