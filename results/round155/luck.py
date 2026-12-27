import sys; sys.argv=["x","GOLD"]
sys.path.insert(0,"results/round155")
import read as Rd, numpy as np, pandas as pd, itertools
T=Rd.T; wk=((pd.DatetimeIndex(T.t)-pd.Timestamp("2014-01-05")).days//7).to_numpy()
rows=[]
for (a,A),(b,B),(c,C),(d,Q),(e,H) in itertools.product(*(x.items() for x in ({k:Rd.B4[k] for k in "SE"},{k:Rd.B30[k] for k in "SE"},Rd.ZN,Rd.TP,Rd.HR))):
    m=np.asarray(A)&np.asarray(B)&np.asarray(C)&np.asarray(Q)&np.asarray(H)
    for st in "ab":
        for ex,need in Rd.EX:
            k,r=Rd.book(m,ex,st,need)
            if len(k)>=100: rows.append(((a,b,c,d,e,st,ex,need),k,r[k]))
tt=np.array([r.mean()/r.std()*np.sqrt(len(r)) for _,_,r in rows]); o=np.argsort(-tt)
print("versions",len(rows),"best t"); [print("  ",rows[i][0],len(rows[i][1]),round(tt[i],2)) for i in o[:4]]
rng=np.random.default_rng(5); best=[]
S0=[(k,r-r.mean(),r.std()) for _,k,r in rows]                    # each version set to zero profit, random sign per week, the same signs for all
for w in range(400):
    s=rng.choice((-1,1),wk.max()+1); best.append(max((r*s[wk[k]]).mean()/sd*np.sqrt(len(k)) for k,r,sd in S0))
print("random worlds with a best t at least as high:",f"{100*np.mean(np.array(best)>=tt.max()):.0f}%", "middle best",round(np.median(best),2))
# before costs, tape, literal
k,r=Rd.book(np.asarray(Rd.B4["S"])&np.asarray(Rd.B30["S"])&np.asarray(Rd.ZN["SDany"]),"VF","a",0)
for n,mk in (("no tape",slice(None)),("tape A",T.A.to_numpy()[k]),("tape X",T.X.to_numpy()[k]),("neither",~(T.A|T.X).to_numpy()[k])):
    v=750*r[k][mk]; print("literal,",n,len(v),f"wins {100*(v>0).mean():.0f}% avg ${v.mean():.0f} total ${v.sum():,.0f}")
print("middle reward for risk to the VWAP:",round(T.rrVFa[k].median(),2))
al=T.rVFa.notna(); print("all shifts with VWAP ahead",al.sum(),f"wins {100*(T.rVFa[al]>0).mean():.0f}% avg ${750*T.rVFa[al].mean():.0f}")
for nm,args in (("best",(("E","S","SDbany","none","3-10"),"a","2",0)),("literal",(("S","S","SDany","AorX","all"),"a","VF",0))):
    (a,b,c,d,e),st,ex,need=args
    k,r=Rd.book(np.asarray(Rd.B4[a])&np.asarray(Rd.B30[b])&np.asarray(Rd.ZN[c])&np.asarray(Rd.TP[d])&np.asarray(Rd.HR[e]),ex,st,need)
    q=pd.DataFrame(dict(t=T.t.iloc[k].to_numpy(),v=750*r[k])); q["y"]=q.t.dt.year;q["m"]=q.t.dt.month
    print(nm); print(q.pivot_table(index="y",columns="m",values="v",aggfunc="sum").round(0).fillna("").to_string()); print("n",q.pivot_table(index="y",columns="m",values="v",aggfunc="count").fillna(0).astype(int).values.tolist()); print(q.groupby("y").v.agg(["sum","count"]).round(0).T.to_string())
