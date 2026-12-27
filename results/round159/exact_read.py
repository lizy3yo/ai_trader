import sys; sys.path.insert(0,"results/round159"); import exact as E, pandas as pd, numpy as np, pickle
Y=E.Y; use=pickle.load(open(Y.OUT/"trades.pkl","rb"))
d=pd.read_pickle(Y.OUT/"exact_exam.pkl"); f=pd.read_pickle(Y.OUT/"exact_funded.pkl")
ERA={"17-22":(0,2191),"23-26":(2191,9999),"26":(3287,9999)}
def ex(g): 
    p,x=g.res=="pass",g.res=="fail"; return "%2.0f/%2.0f/%2.0f"%(100*(p&(g.mo<=2)).mean(),100*(p&(g.mo<=3)).mean(),100*(x&(g.mo<=6)).mean())
print("EXAM: passed in 2 months / in 3 months / failed within 6")
for kind in ("1 Step","2 Step"):
    print("\n##",kind)
    for m in E.MIX:
        for sc in sorted(d.sc.unique()):
            q=d[(d.kind==kind)&(d.mix==m)&(d.sc==sc)]; z=q[q.slip==0]
            if 100*((z.d0<2191)&(z.res=="fail")&(z.mo<=6)).sum()/(z.d0<2191).sum()>25: continue
            print(f"{m:58} {100*sc:3.1f}% ",*(f"{e} {ex(z[(z.d0>=a)&(z.d0<b)])} |" for e,(a,b) in ERA.items()),"worse fills 23-26",*(ex(q[(q.slip==s)&(q.d0>=2191)]) for s in (.05,.15)))
print("\nFUNDED 12 months: $ a month / lost %")
for kind in ("1 Step","2 Step"):
    print("\n##",kind)
    for m in E.MIX:
        for sc in sorted(f.sc.unique()):
            q=f[(f.kind==kind)&(f.mix==m)&(f.sc==sc)]; t=lambda s,a,b:(lambda g:"$%5.0f %3.0f%%"%(g.mo.mean(),100*(g.res=="lost").mean()))(q[(q.slip==s)&(q.d0>=a)&(q.d0<b)])
            if 100*(q[(q.slip==0)&(q.d0<2191)].res=="lost").mean()>5: continue
            print(f"{m:58} {100*sc:4.2f}% 17-22 {t(0,0,2191)} | 23-26 {t(0,2191,9999)} | worse fills 23-26 {t(.05,2191,9999)} | {t(.15,2191,9999)}")
print("\nsizes in $"); 
for m,ns in E.MIX.items(): print(m,{Y.NAMES[n]:int(round(v*1e5)) for n,v in enumerate(E.sizes(use,ns,.025)) if v},"at 2.5%;", [int(round(v*1e5)) for v in E.sizes(use,ns,.01) if v],"at 1%")
