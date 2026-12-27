import sys, pickle
import numpy as np, pandas as pd
sys.path.insert(0,"tools"); import round159 as Y
use=pickle.load(open(Y.OUT/"trades.pkl","rb")); M=Y.combos(use).astype(bool); C=Y.scaled(use,M.astype(np.float32)); ds=np.array(list(Y.starts()))
A=np.zeros((len(ds),len(M),len(Y.SCALE)),np.int16)
for k in range(5): A[k::5]=np.load(Y.OUT/f"screen_{k}.npy")
a,b=ds<2191,(ds>=2191)
S={}
for e,q in (("a",a),("b",b),("26",ds>=3287)):
    x=A[q]; S[e]=dict(p2=100*((x>0)&(x<=61)).mean(0),p3=100*((x>0)&(x<=91)).mean(0),f3=100*((x<0)&(x>=-91)).mean(0),f=100*(x<0).mean(0))
nm=lambda i:" + ".join(np.array(Y.NAMES)[M[i]])
def line(i,j): return f"{nm(i)} | {100*Y.SCALE[j]:g}% | 17-22: 2m {S['a']['p2'][i,j]:.0f} 3m {S['a']['p3'][i,j]:.0f} fail {S['a']['f'][i,j]:.0f} | 23-26: 2m {S['b']['p2'][i,j]:.0f} 3m {S['b']['p3'][i,j]:.0f} fail {S['b']['f'][i,j]:.0f} | 26: 3m {S['26']['p3'][i,j]:.0f} fail {S['26']['f'][i,j]:.0f}"
if __name__=="__main__":
    print("starts",a.sum(),b.sum(),(ds>=3287).sum())
    ok=S["a"]["f"]<=20; v=np.where(ok,S["a"]["p3"],-1); o=np.argsort(-v,axis=None,kind="stable")
    print("## best 15 on 2017-22"); [print(line(*np.unravel_index(k,v.shape))) for k in o[:15]]
    best=v.max(1); js=v.argmax(1); r=np.argsort(-best)[:41]
    print("## share of the best 1% of mixes that hold each strategy, 2017-22 | and picked the same way on 2023-26")
    w=np.where(S["b"]["f"]<=20,S["b"]["p3"],-1).max(1); r2=np.argsort(-w)[:41]
    for n in range(14):
        if n not in (11,13): print(f"{Y.NAMES[n]:16} {100*M[r,n].mean():3.0f}% | {100*M[r2,n].mean():3.0f}%")
    print("how the best 41 of 2017-22 did in 2023-26: 3m %.0f%% fail %.0f%%; all mixes at their own best size 3m %.0f%% fail %.0f%%"%(np.mean([S['b']['p3'][i,js[i]] for i in r]),np.mean([S['b']['f'][i,js[i]] for i in r]),np.mean([S['b']['p3'][i,js[i]] for i in range(len(M)) if best[i]>=0]),np.mean([S['b']['f'][i,js[i]] for i in range(len(M)) if best[i]>=0])))
    # marginal: average change in p3 (2017-22 / 2023-26) of adding one strategy, over all mixes at the size with <=20% failed on 2017-22
    p=np.array([S['a']['p3'][i,js[i]] if best[i]>=0 else np.nan for i in range(len(M))]); q=np.array([S['b']['p3'][i,js[i]] if best[i]>=0 else np.nan for i in range(len(M))]); fq=np.array([S['b']['f'][i,js[i]] if best[i]>=0 else np.nan for i in range(len(M))])
    key={tuple(m):i for i,m in enumerate(M)}
    print("## average effect of adding a strategy to a mix of 3 or more: 3m 17-22, 3m 23-26, failed 23-26")
    for n in range(14):
        if n in (11,13): continue
        d=[]
        for i,m in enumerate(M):
            if m[n] or m.sum()<3: continue
            t=m.copy(); t[n]=True; j=key[tuple(t)]; d.append((p[j]-p[i],q[j]-q[i],fq[j]-fq[i]))
        print(f"{Y.NAMES[n]:16} %+.1f %+.1f %+.1f"%tuple(np.nanmean(d,0)))
    i0,j0=np.unravel_index(o[0],v.shape); print("## pick, one out / one in"); print(line(i0,j0),"| $ a trade:",{Y.NAMES[n]:round(min(C[i0,n]*Y.SCALE[j0],.01)*1e5) for n in range(14) if M[i0,n]})
    for n in range(14):
        if n in (11,13): continue
        t=M[i0].copy(); t[n]^=True; j=key.get(tuple(t)); 
        if j is not None: print(("- " if M[i0,n] else "+ ")+Y.NAMES[n],"|",line(j,js[j]).split(" | ",1)[1])
    print("## known mixes")
    for ns in ([0,1,2,3,4,5],[0,1,2,3,4,5,7],[0,1,2,3,4,5,6,7],[0,1,2,3,4,5,6]):
        t=np.zeros(14,bool); t[ns]=True; j=key[tuple(t)]; print(line(j,js[j]))
