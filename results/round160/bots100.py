import pandas as pd, numpy as np
L={"team_us500":.1,"team_eth":.01,"team_us100":.1,"team_btc":.01,"team_gold":.01,"team_us500_dip":.1,"push_us100":.1,"zone_gold":.01,"zone_btc":.01,"cross_gold":.01}
R={}
for f,l in L.items():
    b=pd.read_csv(f"data/backtests/config_{f}.csv",parse_dates=["open_time","close_time"]); b["k"]=b.risk_amount/b.lots*l; b["p"]=b.pnl/b.lots*l; x=b[b.open_time>="2025-12-01"]; ok=x.k<=3.0; R[f]=b
    print(f"{f:15} since Dec 2025: {len(x)} trades, {100*ok.mean():.0f}% small enough at $100 (smallest trade risks ${x.k.median():.2f}), dollars from those ${x.p[ok].sum():.1f}")
def run(cap,s,e,slip=0):
    ev=pd.concat([R["team_us500"].assign(l=.1),R["team_eth"].assign(l=.01)]); ev=ev[(ev.open_time>=s)&(ev.open_time<e)].sort_values("open_time"); bal=cap; low=cap; n=0
    for r in ev.itertuples():
        t=.02*bal; q=np.floor(t/r.k)
        if q<1: q=1 if r.k<=1.5*t else 0
        if not q: continue
        n+=1; p=r.p*q; bal+=p-(slip*r.k*q if p<0 else 0); low=min(low,bal)
    return bal-cap,cap-low,n
for sl in (0,.05,.15):
    a=np.array([run(100,s,s+pd.DateOffset(months=12),sl) for s in pd.date_range("2023-01-01","2025-11-01",freq="MS")]); print(sl,"12 months: avg %.0f middle %.0f worst %.0f best %.0f | biggest dip below start %.0f | trades %.0f"%(a[:,0].mean(),np.median(a[:,0]),a[:,0].min(),a[:,0].max(),a[:,1].max(),a[:,2].mean()))
