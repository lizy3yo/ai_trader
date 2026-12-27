"""Own account on XM, smallest lots at today's stop sizes (trades since June 2026)."""
import sys, pickle; sys.path.insert(0,"results/round159"); import exact as E, numpy as np, pandas as pd
Y,G0=E.Y,E.G0; TR=pickle.load(open(Y.OUT/"trades.pkl","rb"))
CSV={0:("team_gold",.01),1:("team_btc",.01),2:("team_eth",.01),3:("team_us100",.1),4:("team_us500",.1),5:("team_us500_dip",.1),6:("zone_gold",.01),7:("push_us100",.1),8:("zone_btc",.01),9:("cross_gold",.01)}
risk={}
for n,(f,lot) in CSV.items():
    b=pd.read_csv(f"data/backtests/config_{f}.csv",parse_dates=["open_time"]); x=(b.risk_amount/b.lots*lot)[b.open_time>="2026-06-01"]
    if len(x)<4: x=(b.risk_amount/b.lots*lot).tail(8)
    risk[n]=(x.median(),x.quantile(.9),len(x))
def stats(ns,w=None):
    rows=[]; live={}
    for h0,h1,s,d,g,v,wv,r in TR:
        if g not in ns: continue
        live[s]=[q for q in live.get(s,[]) if q[0]>h0]
        if any(q[1]!=d for q in live[s]): continue
        live[s].append((h1,d)); rows.append((h1,r*(w or {}).get(g,risk[g][0])))
    rows.sort(); t=np.array([a for a,_ in rows]); p=np.array([b for _,b in rows]); e=np.r_[0,np.cumsum(p)]; dd=(np.maximum.accumulate(e)-e).max()
    m=pd.Series(p,index=[G0[min(a,len(G0)-1)].to_period("M") for a in t]).groupby(level=0).sum().reindex(pd.period_range("2017-01","2026-11",freq="M"),fill_value=0)
    return m.mean(),m["2025":].mean(),dd,m.min(),(m>0).mean()*100,len(p)/119
if __name__=="__main__":
    for n in CSV:
        a=stats((n,)); print(f"{Y.NAMES[n]:16} smallest trade risks ${risk[n][0]:.0f} (big one ${risk[n][1]:.0f}, n {risk[n][2]}) | month avg ${a[0]:.0f}, since 2025 ${a[1]:.0f} | worst drop ${a[2]:.0f} | worst month ${a[3]:.0f} | up {a[4]:.0f}% | trades {a[5]:.1f} | 2% needs ${risk[n][0]*50:.0f}")
    for nm,ns in (("team",(0,1,2,3,4,5)),("six",(0,2,3,4,7,9)),("seven",(0,1,2,3,6,8,9)),("nine",(0,1,2,3,4,6,7,8,9)),("indices + push",(3,4,7)),("US100, US500, ETH, BTC",(1,2,3,4)),("US100, ETH, BTC",(1,2,3)),("US100, US500, push, ETH, BTC",(1,2,3,4,7)),("BTC, ETH, US100, 50 line, push",(1,2,3,7,8))):
        a=stats(ns); print(f"{nm:32} month avg ${a[0]:.0f}, since 2025 ${a[1]:.0f} | drop ${a[2]:.0f} | worst month ${a[3]:.0f} | up {a[4]:.0f}% | trades {a[5]:.0f}")
