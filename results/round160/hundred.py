"""$40 on an own XM account at the smallest lots (today's stop sizes), against the $39 2 Step $10K, same starts, 12 months."""
import sys, pickle; sys.path.insert(0,"results/round159"); sys.path.insert(0,"results/round160"); from small import *
r=pd.DataFrame([dict(slip=s,d0=d,k12=0) for s in (0,.05,.15) for d in range(2,3616-365,14)])
def own(ns,slip,d0,cap=40,perfect=None):
    bal=cap; h=d0*24; live={}; ev=[]
    for h0,h1,s,d,g,v,w,x in SUB[ns]:
        if h0<h or h0>=h+8766: continue
        live[s]=[q for q in live.get(s,[]) if q[0]>h0]
        if any(q[1]!=d for q in live[s]): continue
        live[s].append((h1,d)); ev.append((h1,x-(slip if x<0 else 0),g))
    low=cap
    for _,x,g in sorted(ev):
        k=risk[g][0]*(perfect or 1)
        if bal<max(10,k): break
        bal+=k*x; low=min(low,bal)
    return bal-cap,low
SETS={"US500 + ETH breakout":(2,4),"ETH breakout only":(2,),"US500, ETH, 50 Line Bitcoin":(2,4,8),"First push only":(7,),"US500, ETH, 50 Line, First push, 20/50":(2,4,6,7,8)}
SUB={ns:[t for t in TR if t[4] in ns] for ns in [*SETS.values(),(0,1,2,3,4,6,7,8,9)]}
for sl in (0,.05,.15):
    q=r[r.slip==sl]; q=q[q.d0>=2191]; k=q.k12.to_numpy(); print(f"\nlosers {sl}R worse, starts 2023 on, {len(q)}\n  prop: avg {k.mean():.0f} middle {np.median(k):.0f} low 10% {np.quantile(k,.1):.0f} high 10% {np.quantile(k,.9):.0f} | nothing back {100*(k<=-88).mean():.0f}% | above zero {100*(k>0).mean():.0f}%")
    for n,ns in SETS.items():
        a=np.array([own(ns,sl,d,100) for d in q.d0]); print(f"  own {n}: avg {a[:,0].mean():.0f} middle {np.median(a[:,0]):.0f} low 10% {np.quantile(a[:,0],.1):.0f} high 10% {np.quantile(a[:,0],.9):.0f} | ever down by half {100*(a[:,1]<=50).mean():.0f}% | above zero {100*(a[:,0]>0).mean():.0f}%")
    a=np.array([own((0,1,2,3,4,6,7,8,9),sl,d,2600)[0]*100/2600 for d in q.d0]); print(f"  own, if every size could be shrunk to fit (nine strategies at the $2,600 sizes, scaled): avg {a.mean():.0f} middle {np.median(a):.0f} low 10% {np.quantile(a,.1):.0f} high 10% {np.quantile(a,.9):.0f}")
