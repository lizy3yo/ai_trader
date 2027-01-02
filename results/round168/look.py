import sys; sys.path[:0]=["tools","results/round168"]; import numpy as np,pandas as pd,round162 as Z,round168 as W,quick as K,order as O
W.signals=O.mk(8); m,S=K.sig(); s=S[5]; b=m.bars(5,1,(8,13)); e=b["end"]
f=lambda j:pd.DatetimeIndex(m.t[j]).tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT")
T,B,A=(np.load(K.TMP/f"{x}.npy",mmap_mode="r") for x in("T","B0","A0"))
ny=f(s.j); mn=ny.tz_convert("Asia/Manila"); w=np.where((mn>=pd.Timestamp("2026-10-15 15:00",tz="Asia/Manila"))&(mn<=pd.Timestamp("2026-10-15 23:00",tz="Asia/Manila")))[0]
E8,E13,E21=(Z.ema(b["C"],k) for k in(8,13,21))
for i in w:
    r=s.iloc[i]; ix=int(np.searchsorted(e,r.j)); print("\n",mn[i],"d",r.d)
    for k in range(ix-4,ix+3): print(" *" if k==ix else "  ",f([min(e[k],m.n-1)]).tz_convert("Asia/Manila")[0].strftime("%H:%M"),*(round(float(b[c][k]),2) for c in "OHLC"),"8/13/21",round(E8[k],2),round(E13[k],2),round(E21[k],2))
    t=ny[i].tz_convert("Europe/Athens").tz_localize(None).value//10**6; a=np.searchsorted(T,t); z=np.searchsorted(T,t+300000); g=5*((B[a:z]-A[a]) if r.d>0 else (B[a]-A[a:z])); q=int(np.argmax(g)); print("  best in next candle $",round(float(g.max()),2),"after s",(T[a+q]-T[a])/1000,"worst $ before it",round(float(g[:q+1].min()),2),"end $",round(float(g[-1]),2),"spread",round(float(A[a]-B[a]),2))
