"""$100, ten bots, 1% (bots' own rule) if XM Micro lots are 10x smaller (0.1 of a 1/100 lot, step a tenth of the minimum). 2026-12-31.
gold = only gold 10x smaller (XM partner terms: micro gold lot 1 oz, help center: minimum 0.1), all = every market 10x smaller (NOT confirmed)"""
import sys, io, contextlib; sys.path.insert(0,"results/round160")
with contextlib.redirect_stdout(io.StringIO()): import hundred1pct as H
import numpy as np, pandas as pd
from multiprocessing import Pool
G=["Breakout gold","20/50 Gold","Crossover Gold"]
def data(w):
    d=H.D.copy(); i=d.n.isin(G) if w=="gold" else d.n.notna()&(w=="all"); d.loc[i,["k","m"]]/=10; d.loc[i,"step"]=.1; return d
def job(a):
    w,sl=a; d=data(w); S=pd.date_range("2023-01-01","2025-11-01",freq="MS")
    q=np.array([H.run(d,s,s+pd.DateOffset(months=12),"bot",sl) for s in S]); p=q[:,0]; o=f"{w:9} worse {sl:<4} avg {p.mean():.0f} mid {np.median(p):.0f} worst {p.min():.0f} best {p.max():.0f} down {100*(p<0).mean():.0f}% drop {100*q[:,4].max():.0f}% trades {q[:,2].mean():.0f} skipped {q[:,3].mean():.0f}"
    if sl==0:
        x=d[d.o>="2025-12-01"]; o+="\n  fit $1.50: "+", ".join(f"{n} ${g.k.median():.2f} {100*(g.k<=1.5).mean():.0f}%" for n,g in x.groupby("n"))
        for y in range(2017,2027):
            r=[]; t=H.run(d,pd.Timestamp(y,1,1),pd.Timestamp(y+1,1,1),"bot",0,100,.01,r); p=[0.]*12; c=[0]*12
            for a,v,_ in r: i=a.month-1 if a.year==y else 11; p[i]+=v; c[i]+=1
            o+=f'\n  "{y}":{[[round(float(v)) for v in p],c,round(float(t[0]))]},'.replace(" ","")
    return o
if __name__=="__main__":
    with Pool(4) as p: r=p.map(job,[(w,s) for w in("standard","gold","all") for s in(0,.15)],chunksize=1)
    print("\n".join(r)); open("results/round160/hundred_micro.txt","w").write("\n".join(r))
