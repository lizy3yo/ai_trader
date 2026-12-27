import sys,io,contextlib; sys.path.insert(0,"results/round160")
with contextlib.redirect_stdout(io.StringIO()): import lowlot as W
import pandas as pd,numpy as np,json
D=W.D; tz=D.o.dt.tz; A={"calm3":["US500 breakout","ETH breakout","50 Line Bitcoin"],"calm4":["US500 breakout","ETH breakout","50 Line Bitcoin","US500 dip-buyer"],"calm4+20/50":["US500 breakout","ETH breakout","50 Line Bitcoin","US500 dip-buyer","20/50 Gold"],"ten":list(D.n.unique())}
S=pd.date_range("2023-01-01","2025-11-01",freq="MS",tz=tz); J={}
for a,ns in A.items():
    d=D[D.n.isin(ns)].reset_index(drop=True)
    for sl in (0,.05,.15):
        q=np.array([W.run(d,s,s+pd.DateOffset(months=12),sl) for s in S]); print(f"{a:12} worse {sl:<4} avg {q[:,0].mean():.0f} middle {np.median(q[:,0]):.0f} worst {q[:,0].min():.0f} best {q[:,0].max():.0f} | half gone at some point {100*(q[:,1]<=50).mean():.0f}% | lost $80+ at the end {100*(q[:,0]<=-80).mean():.0f}% | under $20 at some point {100*(q[:,1]<20).mean():.0f}% | trades {q[:,2].mean():.0f}")
    if a in("calm4","ten"):
        J[a]={}
        for y in range(2017,2027):
            rec=[]; t=W.run(d,pd.Timestamp(y,1,1,tz=tz),pd.Timestamp(y+1,1,1,tz=tz),0,100,rec); p=[0]*12; c=[0]*12
            for q in rec: i=q[0].month-1 if q[0].year==y else 11; p[i]+=q[1]; c[i]+=1
            J[a][y]=[[round(x) for x in p],c,round(t[0]),round(t[1])]; print(y,J[a][y][2:],sum(c))
x=D[D.n=="US500 dip-buyer"]; print("dip-buyer worst single trade $%.0f, since 2017 $%.0f"%((x.r*x.k).min(),(x[x.o>="2017"].r*x[x.o>="2017"].k).min()))
print(json.dumps(J,separators=(",",":")))
