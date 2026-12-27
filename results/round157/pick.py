"""The pick (US100 5m, push .35, stop 2 ATR, 5R or close) and its neighbours, shifts, spreads"""
import numpy as np, pandas as pd, sys
sys.path.insert(0,"results/round157"); from read import cells
C=pd.read_pickle("results/round157/cells_US100Cash.pkl")
q=C[(C.kind=="E0")]; 
print("neighbours (E0, no 4h filter):",len(q[q.f4h==0]),"up in all periods:",((q.f4h==0)&(q["17-22"]>0)&(q["23-24"]>0)&(q["25-26"]>0)).sum())
print(q[(q.f4h==0)&(q.tg.isin([2,3,5,99]))].pivot_table(index=["tf","p"],columns=["stop","tg"],values="tot").round(-3).to_string())
def line(n,T):
    for p,s,t in ((.35,"S2",5),(.35,"S2",99),(.35,"S3",99)):
        g=T[(T.tf==5)&(T.p==p)&(T.kind=="E0")]; r=g[f"{s} {t}"]; e=750*r.cumsum(); m=750*r.groupby(pd.to_datetime(g.day,unit="D").dt.to_period("M")).sum()
        print(f"{n:9} p{p} {s} {t:2}: {len(g)} trades {100*(r>0).mean():.0f}% ${750*r.sum():9,.0f} drop ${(e.cummax()-e).max():7,.0f} | 17-22 {750*r[g.y<=2022].sum():8,.0f} 23-24 {750*r[g.y.between(2023,2024)].sum():8,.0f} 25-26 {750*r[g.y>=2025].sum():8,.0f} t {r.mean()/r.std()*len(r)**.5:.1f} yrs {(r.groupby(g.y).sum()>0).sum()} mo up {100*(m>0).mean():.0f}% stop med {g['D'+s].median():.0f} sp/stop {(g.sp/g['D'+s]).median():.3f}")
for n in ("","_s1","_s2","_s3","_s4","_x1.5","_x2"): line(n or "base",pd.read_pickle(f"results/round157/US100Cash{n}.pkl"))
T=pd.read_pickle("results/round157/US100Cash.pkl"); g=T[(T.tf==5)&(T.p==.35)&(T.kind=="E0")]
for n,k in (("buys",g.d>0),("sells",g.d<0),("with 4h",g.with4h),("against",~g.with4h)):
    r=g[k]["S2 5"]; y=g[k].y; print(n,len(r),round((r>0).mean(),2),[round(750*r[a].sum()) for a in (y<=2022,y.between(2023,2024),y>=2025)])
print((750*g["S2 5"].groupby(g.y).sum()).round().astype(int).to_dict())
