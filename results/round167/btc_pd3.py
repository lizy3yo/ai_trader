"""Weekday version of the yesterday-break: cost steps, late entry, luck, XM's real cost, and dollars a month. Also First Candle gold at B."""
import sys,io,contextlib; sys.path.insert(0,"results/round167"); import numpy as np,pandas as pd
with contextlib.redirect_stdout(io.StringIO()): import btc_pd as P
from btc_big import rep
f=P.pdb(); wk=lambda x:x[x.t.dt.dayofweek<5].reset_index(drop=True)
for c in (0,6,12,18,24,40,48): rep(f"weekdays 1.5/2 ${c}",wk(P.book(*f,15,1.5,2,cost=c/9e4)))
for L in (1,2,3,5): rep(f"weekdays $12 {L} min late",wk(P.book(*f,15,1.5,2,late=L)))
for L in (1,5): rep(f"weekdays XM $40 {L} min late",wk(P.book(*f,15,1.5,2,late=L,cost=40/9e4)))
X=wk(P.book(*f,15,1.5,2)); u=X.R.groupby(X.t.dt.year).sum(); print("   by year $12",u.round().astype(int).to_dict()); w=X.R.groupby(X.t.dt.dayofweek).agg(["size","mean"]).round(3); print("   weekday",w.to_dict("index")); h=pd.cut(X.t.dt.hour,[-1,2,5,8,11,14,17,23]); print("   hour",X.R.groupby(h,observed=True).agg(["size","mean"]).round(2).to_dict("index")); print("   median stop $ per coin 2026",X[X.t.dt.year==2026].D.median().round(),"hold: out within 4h")
