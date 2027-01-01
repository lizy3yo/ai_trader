"""$100 on an own XM account with all ten bots at 1% a trade, real smallest lots (ETH 0.02). 2026-12-31.
Stops scaled to today's price (stop / price at entry x price now). Closed trades only, margin at 1:100.
A bot = the bots' own rule: 1% of the balance, lots rounded down, smallest lot taken if it risks at most 1.5x, else skipped
B force = same, but the smallest lot is taken whatever it risks
C exact = every trade exactly 1% (as if lots could shrink to any size)"""
import json, numpy as np, pandas as pd
from pathlib import Path
B={"team_gold":("gold","Breakout gold"),"team_btc":("btcusd","Breakout Bitcoin"),"team_eth":("ethusd","Breakout Ethereum"),"team_us100":("us100cash","US100 breakout"),"team_us500":("us500cash","US500 breakout"),"team_us500_dip":("us500cash","S&P dip-buyer"),"push_us100":("us100cash","First push"),"zone_gold":("gold","20/50 Gold"),"zone_btc":("btcusd","50 Line Bitcoin"),"cross_gold":("gold","Crossover Gold")}
SIX=[v[1] for v in list(B.values())[:6]]
D=[]
for f,(s,n) in B.items():
    e=json.load(open(f"data/{s}_econ.json")); q=pd.read_csv(f"data/{s}_h1.csv"); q.columns=[c.strip().lower() for c in q.columns]
    q=pd.DataFrame(dict(t=pd.to_datetime(q.iloc[:,0]).astype("datetime64[ns]"),px=q["close"])).sort_values("t"); now=q.px.iloc[-1]
    b=pd.read_csv(f"data/backtests/config_{f}.csv"); o,c=(pd.to_datetime(b[k]).astype("datetime64[ns]") for k in("open_time","close_time"))
    d=pd.DataFrame(dict(o=o,c=c,R=b.pnl/b.risk_amount,per=b.risk_amount/b.lots)).sort_values("o"); d=pd.merge_asof(d,q,left_on="o",right_on="t",direction="nearest")
    d["k"]=d.per*e["volume_min"]*now/d.px; d["step"]=e["volume_step"]/e["volume_min"]; d["m"]=e["volume_min"]*e["contract_size"]*now/100; d["n"]=n
    D.append(d); y=d[d.o>="2025-12-01"]
    print(f"{n:18} smallest lot {e['volume_min']}: usual risk ${y.k.median():6.2f} (10-90% ${y.k.quantile(.1):.2f}-{y.k.quantile(.9):.2f}) margin ${d.m[0]:.0f} | trades Dec25+ {len(y)} fit $1.50: {100*(y.k<=1.5).mean():.0f}% | account for 1%: ${y.k.median()*100:,.0f} ($ {y.k.median()/1.5*100:,.0f} with the 1.5x rule) | R total 2017+ {d[d.o>='2017'].R.sum():.0f}, {d.o.min().date()}..{d.o.max().date()}")
D=pd.concat(D).sort_values("o",kind="stable").reset_index(drop=True)
def run(d,s,e,mode,slip=0,cap=100,pct=.01,rec=None):
    bal=low=pk=cap; dd=0; op=[]; n=miss=0; x=d[(d.o>=s)&(d.o<e)]
    def close(t):
        nonlocal bal,low,pk,dd
        for q in sorted([q for q in op if q[0]<=t]):
            bal+=q[1]; low=min(low,bal); pk=max(pk,bal); dd=max(dd,1-bal/pk); op.remove(q)
            if rec is not None: rec.append((q[0],q[1],q[3]))
    for i,r in enumerate(x.itertuples()):
        close(r.o); t=pct*bal
        if mode=="exact": u,m=t/r.k,0
        else:
            u=np.floor(t/r.k/r.step+1e-9)*r.step
            if u<1: u=1 if (r.k<=1.5*t or mode=="force") else 0
            m=u*r.m
            if u and (bal-sum(q[2] for q in op)<m or bal<=0): u=0
        if u<=0: miss+=1; continue
        n+=1; op.append((r.c,r.k*u*(r.R-(slip if r.R<0 else 0)),m,r.n,i))
    close(pd.Timestamp.max); return bal-cap,low,n,miss,dd
if __name__=="__main__":
    S=pd.date_range("2023-01-01","2025-11-01",freq="MS")
    for g,ns in (("all ten",list(D.n.unique())),("six running",SIX)):
        d=D[D.n.isin(ns)]
        for mode in ("bot","force","exact"):
            for sl in (0,.15):
                a=np.array([run(d,s,s+pd.DateOffset(months=12),mode,sl) for s in S]); p=a[:,0]
                print(f"{g:12}{mode:6} worse {sl:<4} avg {p.mean():6.1f} mid {np.median(p):6.1f} worst {p.min():6.1f} best {p.max():6.1f} | ended down {100*(p<0).mean():3.0f}% below half {100*(a[:,1]<=50).mean():3.0f}% under $20 {100*(a[:,1]<20).mean():3.0f}% | biggest drop {100*a[:,4].max():.0f}% | trades {a[:,2].mean():.0f} skipped {a[:,3].mean():.0f}")
    J={}
    for mode in ("bot","force","exact"):
        J[mode]={}
        for y in range(2017,2027):
            rec=[]; t=run(D,pd.Timestamp(y,1,1),pd.Timestamp(y+1,1,1),mode,0,100,.01,rec); p=[0.]*12; c=[0]*12
            for a,x,_ in rec: i=a.month-1 if a.year==y else 11; p[i]+=x; c[i]+=1
            J[mode][y]=[[round(x,1) for x in p],c,round(t[0],1),round(t[1],1)]; print(mode,y,J[mode][y],"skipped",t[3])
        rec=[]; run(D,pd.Timestamp("2025-12-01"),pd.Timestamp("2027"),mode,0,100,.01,rec); print(mode,"by bot from Dec 2025:",pd.DataFrame(rec,columns=["t","p","n"]).groupby("n").p.agg(["size","sum"]).round(1).to_dict("index"))
    json.dump(J,open("results/round160/hundred1pct.json","w"),separators=(",",":"))
