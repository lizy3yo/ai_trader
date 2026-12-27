"""Every bot always at XM's smallest lot on $100 (no size limit), today's stop size, 1:100 leverage, closed trades only."""
import pandas as pd, numpy as np, json, sys
L={"team_us500":(.1,1,"US500 breakout"),"team_eth":(.01,1,"ETH breakout"),"team_us100":(.1,1,"US100 breakout"),"team_btc":(.01,1,"BTC breakout"),"team_gold":(.01,100,"Gold breakout"),"team_us500_dip":(.1,1,"US500 dip-buyer"),"push_us100":(.1,1,"First push"),"zone_gold":(.01,100,"20/50 Gold"),"zone_btc":(.01,1,"50 Line Bitcoin"),"cross_gold":(.01,100,"Crossover Gold")}
D=[]
for f,(l,c,n) in L.items():
    b=pd.read_csv(f"data/backtests/config_{f}.csv",parse_dates=["open_time","close_time"]); px={'gold': 4065.64, 'btc': 75956.35, 'eth': 2235.82, 'us100': 25081.0, 'us500': 7001.0}; pc=next(v for z,v in px.items() if z in f)
    x=b[b.open_time>="2025-12-01"]; k=(x.risk_amount/x.lots*l).median(); m=pc*l*c/100
    D.append(pd.DataFrame(dict(o=b.open_time,c=b.close_time,r=b.pnl/b.risk_amount,k=k,m=m,n=n))); print(f"{n:16} lowest lot {l}: risks ${k:.2f}, needs ${m:.0f} margin at 1:100, last trade {b.open_time.max().date()}")
D=pd.concat(D).sort_values("o").reset_index(drop=True)
def run(d,s,e,slip=0,cap=100,rec=None):
    bal=low=cap; op=[]; n=0; miss=0
    def close(t):
        nonlocal bal,low
        for q in sorted([q for q in op if q[0]<=t]): bal+=q[1]; low=min(low,bal); op.remove(q); rec is not None and rec.append(q)
    for r in d[(d.o>=s)&(d.o<e)].itertuples():
        close(r.o)
        if bal-sum(q[2] for q in op)<max(r.m,r.k): miss+=1; continue
        n+=1; op.append((r.c,r.k*(r.r-(slip if r.r<0 else 0)),r.m,n))
    close(pd.Timestamp.max.tz_localize(D.o.dt.tz)); return bal-cap,low,n,miss
if __name__=="__main__":
    tz=D.o.dt.tz; S=pd.date_range("2023-01-01","2025-11-01",freq="MS",tz=tz)
    for n in [*D.n.unique(),"ALL TEN"]:
        d=D if n=="ALL TEN" else D[D.n==n]
        for sl in (0,.15):
            a=np.array([run(d,s,s+pd.DateOffset(months=12),sl) for s in S]); print(f"{n:16} worse {sl:<4} avg {a[:,0].mean():5.0f} middle {np.median(a[:,0]):5.0f} worst {a[:,0].min():5.0f} best {a[:,0].max():5.0f} | lost half or more at some point {100*(a[:,1]<=50).mean():3.0f}% | ended down {100*(a[:,0]<0).mean():3.0f}% | trades {a[:,2].mean():.0f} skipped {a[:,3].mean():.0f}")
    o={}
    for y in range(2017,2027):
        rec=[]; t=run(D,pd.Timestamp(y,1,1,tz=tz),pd.Timestamp(y+1,1,1,tz=tz),0,100,rec); p=[0]*13; c=[0]*13
        for q in rec: i=q[0].month-1 if q[0].year==y else 12; p[i]+=q[1]; c[i]+=1
        o[y]=[[round(x) for x in p],c,round(t[0]),round(t[1])]; print(y,o[y],"skipped",t[3])
    json.dump(o,open("results/round160/lowlot.json","w"),separators=(",",":"))
