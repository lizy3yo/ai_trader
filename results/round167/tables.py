import sys,io,contextlib,json; sys.path.insert(0,"results/round167"); import numpy as np,pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import btc_pd as P, btc2050_second as C
U=33; f=P.pdb(); S={"x_ex":C.run(12),"x_xm":C.run(40),"b_ex":P.book(*f,15,1.5,2),"b_xm":P.book(*f,15,1.5,2,cost=40/9e4),"p_xm":pd.read_pickle("results/round167/btc_po10.pkl")}; out={}
for k,x in S.items():
    u=x.R*U; g=u.groupby([x.t.dt.year,x.t.dt.month]).agg(["sum","size"]); out[k]=[[[int(round(g.loc[(y,m),"sum"])),int(g.loc[(y,m),"size"])] if (y,m) in g.index else 0 for m in range(1,13)] for y in range(2017,2027)]
    ms=u.groupby(x.t.dt.to_period("M")).sum(); e=np.r_[0,u.cumsum()]; yr=u.groupby(x.t.dt.year).sum().round().astype(int)
    print(k,len(x),"win",round(100*(u>0).mean()),"total",round(u.sum()),"a month",round(u.sum()/114),"2025-26 a month",round(u[x.t>="2025-01-01"].sum()/23),"drop",round((np.maximum.accumulate(e)-e).max()),"months up",(ms>0).sum(),"/",len(ms),"best",ms.idxmax(),round(ms.max()),"worst",ms.idxmin(),round(ms.min()),yr.to_dict())
json.dump(out,open("results/round167/tables.json","w"),separators=(",",":"))
