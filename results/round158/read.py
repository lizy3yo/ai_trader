import pandas as pd, numpy as np, sys
sys.path.insert(0,"tools"); import round158 as X
pd.set_option("display.width",220,"display.max_rows",400)
FEE={"2 Step":261,"1 Step":287}
def tab(s):
    d=pd.read_pickle(X.OUT/f"exam_{s}.pkl"); d["era"]=np.where(d.d0<2191,"2017-22","2023-26")
    def f(g):
        p,x=g.res=="pass",g.res=="fail"; w=lambda m:(100*(p&(g.mo<=m)).mean())
        return pd.Series(dict(p2=w(2),p3=w(3),p6=w(6),f3=100*(x&(g.mo<=3)).mean(),fail=100*x.mean(),ok=100*p.mean(),mid=g.mo[p].median(),n=len(g)))
    return d.groupby(["kind","set","mult","era"]).apply(f,include_groups=False).round(1)
if __name__=="__main__":
    T={s:tab(s) for s in ("0","0.05","0.15")}
    t=T["0"]
    for k in ("2 Step","1 Step"):
        a=t.loc[k].unstack("era"); q=a[a[("fail","2017-22")]<=25].sort_values(("p3","2017-22"),ascending=False)
        print("\n##",k,"failed<=25% in 2017-22, best 12 by passed in 3 months"); print(q[[(c,e) for c in ("p2","p3","p6","fail","ok","mid") for e in ("2017-22","2023-26")]].head(12).to_string())
        pick=q.index[0]; print("PICK",pick); 
        for s in T: print("  worse by",s); print(T[s].loc[(k,*pick)].to_string())
    print("\n## all sets, 2 Step, 2023-26, passed in 3 months / failed"); 
    z=t.loc["2 Step"].xs("2023-26",level="era"); print(z.p3.unstack("mult").to_string()); print(z.fail.unstack("mult").to_string()); print(z.mid.unstack("mult").to_string())
    print("\n## funded, 12 months, 2 Step")
    for s in ("0","0.05","0.15"):
        d=pd.read_pickle(X.OUT/f"funded_{s}.pkl"); d=d[d.kind=="2 Step"]; d["era"]=np.where(d.d0<2191,"2017-22","2023-26")
        g=d.groupby(["set","mult","era"]).agg(lost=("res",lambda x:100*(x=="lost").mean()),mo=("mo","mean")).round(0).unstack("era"); print("worse by",s); print(g[g.index.get_level_values(1)<=1.5].to_string())
