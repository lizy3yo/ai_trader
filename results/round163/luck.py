"""Luck over the whole round (random sign for each day, same for all versions), overlap with the running bots, money by month. -> luck.txt"""
import numpy as np, pandas as pd, sys, json
sys.path.insert(0,"tools"); d=pd.read_pickle("results/round163/all.pkl"); d=d[d["mult"]==1]; d["day"]=d.tin//1440; d["k"]=d.fam+"|"+d.ver+"|"+d.sym
P=d.pivot_table(index="day",columns="k",values="R",aggfunc="sum",fill_value=0); n=d.groupby("k").size(); P=P[n.index[n>=100]]; A=P.to_numpy(); t=A.sum(0)/np.sqrt((A**2).sum(0)); r=np.random.default_rng(163)
se=np.sqrt((A**2).sum(0)); B=A-0; mx=np.array([((r.choice([-1.,1.],len(B))@B)/se).max() for _ in range(2000)]); L=[f"{P.shape[1]} versions with 100+ trades, best t {t.max():.2f} ({P.columns[t.argmax()]}); by luck the best of all is on average {mx.mean():.2f}, 95% mark {np.quantile(mx,.95):.2f}, 99.9% {np.quantile(mx,.999):.2f}, max {mx.max():.2f}"]
def bot(f):
    b=pd.read_csv(f"data/backtests/config_{f}.csv",parse_dates=["open_time","close_time"]); s=(b.pnl/b.risk_amount).groupby(b.open_time.dt.normalize()).sum(); return s,b.groupby(b.open_time.dt.normalize()).direction.first()
O={k:bot(k) for k in("push_us100","team_us100","team_us500")}
for v in("no stop, to 11:00","stop 3, to 11:00","stop 3, no 1m exit, to 11:00","stop 3, to 10:00"):
    g=d[(d.fam=="A PO10")&(d.sym=="US100Cash")&(d.ver==v)].copy(); g["dt"]=pd.to_datetime(g.tin,unit="m"); s=g.groupby(g.dt.dt.normalize()).R.sum(); si=g.groupby(g.dt.dt.normalize()).d.first(); L.append("\n## "+v+f"  worst trade {g.R.min():.1f}R, longest losing run {max((len(x) for x in ''.join('L' if x<0 else 'W' for x in g.R).split('W')),default=0)}, buys {g.R[g.d>0].sum():.0f}R of {(g.d>0).sum()}, sells {g.R[g.d<0].sum():.0f}R of {(g.d<0).sum()}, without best 5 trades {g.R.sum()-g.R.nlargest(5).sum():.0f}R, median minutes held {(g.tout-g.tin).median():.0f}")
    for k,(b,di) in O.items():
        ix=s.index.union(b.index); c=np.corrcoef(s.reindex(ix,fill_value=0),b.reindex(ix,fill_value=0))[0,1]; same=[x for x in s.index if x in di.index and (di[x]=="LONG")==(si[x]>0)]; no=s[~s.index.isin(same)]
        L.append(f"   {k}: daily correlation {c:.2f}; same side the same day {len(same)} of {len(s)}: {s[same].mean():+.2f}R, the other {len(no)}: {no.mean():+.2f}R; {k} on those same days {b.reindex(same).mean():+.2f}R")
    y=g.groupby(g.dt.dt.year).R.agg(["size","sum"]).round(1); L.append("   years "+", ".join(f"{a}: {b['sum']:+.0f}R/{b['size']:.0f}" for a,b in y.iterrows()))
    J={}
    for (a,b),q in g.groupby([g.dt.dt.year,g.dt.dt.month]): J.setdefault(int(a),[[0]*12,[0]*12]); J[a][0][b-1]=round(q.R.sum()*33); J[a][1][b-1]=len(q)
    L.append("   $33 "+json.dumps(J,separators=(",",":")))
print("\n".join(L)); open("results/round163/luck.txt","w").write("\n".join(L))
