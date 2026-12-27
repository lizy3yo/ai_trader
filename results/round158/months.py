"""Year x month profit at the sizes used on a $100K account (closed trades, before any limit or split)."""
import json, pickle, sys
import numpy as np, pandas as pd
sys.path.insert(0,"tools"); import round158 as X
TR=pickle.load(open(X.OUT/"trades.pkl","rb")); out={}
for key,name,m in (("exam","team + push",1),("after","team + 20/50",.5),("team","team",1),("push","push",1),("z","20/50",1)):
    live={}; rows=[]
    for h0,h1,s,d,g,v,w,r,q in TR:
        if g not in X.SETS[name]: continue
        live[s]=[y for y in live.get(s,[]) if y[0]>h0]
        if any(y[1]!=d for y in live[s]): continue
        live[s].append((h1,d)); rows.append((X.G0[min(h1,len(X.G0)-1)],r*X.BASE[g]*m*1e5))
    t=pd.DataFrame(rows,columns=["t","p"]); g=t.groupby([t.t.dt.year,t.t.dt.month]).p.agg(["sum","size"]); g["sum"]=g["sum"].round().astype(int)
    out[key]={f"{y}-{mm}":[int(a),int(n)] for (y,mm),(a,n) in g.iterrows()}
    x=g["sum"]; e=t.sort_values("t").p.cumsum(); print(key,"trades",len(t),"wins %.0f%%"%(100*(t.p>0).mean()),"total",x.sum(),"avg month",round(x.sum()/119),"since 2025",round(x.loc[2025:].sum()/23),"best",x.idxmax(),x.max(),"worst",x.idxmin(),x.min(),"drop",round((e.cummax()-e).max()), "years",x.groupby(level=0).sum().to_dict())
json.dump(out,open(X.OUT/"months.json","w"),separators=(",",":")); print(json.dumps({k:out[k] for k in ("exam","after","z")},separators=(",",":")))
