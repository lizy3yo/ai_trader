import numpy as np,pandas as pd,json
T=pd.read_pickle("results/round157/US100Cash.pkl"); g=T[(T.tf==5)&(T.p==.35)&(T.kind=="E0")]; r=g["S2 5"]
for sl in (0,1,2,4): x=r-np.where(r<0,sl/g.DS2,0); print("stop slips",sl,"points:",[round(750*x[k].sum()) for k in (g.y<=2022,g.y.between(2023,2024),g.y>=2025)],"total",round(750*x.sum()))
d=pd.to_datetime(g.day,unit="D"); e=(750*r).cumsum(); u=e.cummax()-e; b=u.idxmax(); a=e[:b].idxmax(); print("worst drop",d[a].date(),"to",d[b].date(),round(u.max()))
s=(r<=0).astype(int); print("losses in a row",int(s.groupby((s==0).cumsum()).sum().max()))
for y in (2023,2024,2025,2026): k=g.y==y; print(y,"stop median",round(g.DS2[k].median()),"spread",round(g.sp[k].median(),1),"trades",k.sum(),"wins %.0f%%"%(100*(r[k]>0).mean()),"avg win $%.0f avg loss $%.0f"%(750*r[k&(r>0)].mean(),750*r[k&(r<=0)].mean()))
m=(750*r).groupby(d.dt.to_period("M")).agg(["sum","size"]); print("best",m["sum"].idxmax(),round(m["sum"].max()),"worst",m["sum"].idxmin(),round(m["sum"].min()),"months",len(m))
for lo in ("2023","2025"): q=m[lo:]; print("a month from",lo,round(q["sum"].mean()),"up",round((q["sum"]>0).mean(),2),"trades",round(q["size"].mean(),1))
t=pd.to_datetime(g.day*1440+0,unit="m"); z=np.load("data/backtests/r149/US100Cash.npz"); mi=z["t"][z["t"]>=23667840][g.j]%1440; print("entry time quartiles NY",[f"{int(x)//60}:{int(x)%60:02d}" for x in np.quantile(mi,[.1,.25,.5,.75,.9])])
print(json.loads(open("data/us100cash_econ.json").read()))
print("full 5R targets",round((r>=5).mean(),3), "last 12 trades"); print(g.assign(date=d,tm=mi)[["date","tm","d","DS2","S2 5"]].tail(14).to_string())
