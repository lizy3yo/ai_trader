"""By hand you have MT5's own ATR numbers. Does the rule still work with yesterday's D1 ATR(14) in place of the session average, and with MT5's simple 5m ATR?"""
import sys; sys.path[:0]=["tools"]
import numpy as np,pandas as pd,round157 as R
m=R.M("US100Cash"); S=R.sessions(m,570); B=R.candles(m,5,0)
k=(m.t+420)//1440; cut=np.flatnonzero(np.r_[True,k[1:]!=k[:-1]]); H,L=np.maximum.reduceat(m.h,cut),np.minimum.reduceat(m.l,cut); C=m.c[np.r_[cut[1:],len(k)]-1]; pc=np.r_[C[0],C[:-1]]
atrd=pd.Series(np.fmax(H,pc)-np.fmin(L,pc)).rolling(14).mean().to_numpy(); kd=k[cut]
q=np.array([atrd[np.searchsorted(kd,(m.t[a]+420)//1440)-1] for _,a,*_ in S]); adr=np.array([s[4] for s in S]); print("session average / D1 ATR:",np.nanpercentile(adr/q,[10,50,90]).round(3))
c0=np.r_[B["C"][0],B["C"][:-1]]; simple=pd.Series(np.fmax(B["H"],c0)-np.fmin(B["L"],c0)).rolling(14).mean().to_numpy(); wild=B["A"]
def test(name,f,A):
    B["A"]=A; r=[]
    for (day,a,e,O,_),v in zip(S,q):
        x=f(day,_,v)
        if not x>0: continue
        i,z=np.searchsorted(B["end"],m.t[a]+5),np.searchsorted(B["end"],day*1440+955)
        for kind,d,b,ref in R.signals(B,i,z,O,x,870,.35):
            if kind=="E0":
                j=int(np.searchsorted(m.t,B["end"][b]))
                if j<e-1: r.append((day,R.walk(m,j,d,[2*A[b]],e)[3]))
            break
    r=pd.DataFrame(r,columns=["day","r"]); y=pd.to_datetime(r.day,unit="D").dt.year; e=750*r.r.cumsum()
    print(f"{name:52} {len(r)} trades {100*(r.r>0).mean():.0f}% ${750*r.r.sum():,.0f} drop ${(e.cummax()-e).max():,.0f}",[round(750*r.r[g].sum()) for g in (y<=2022,y.between(2023,2024),y>=2025)],"years up",(r.r.groupby(y).sum()>0).sum())
test("bot rule",lambda d,a,v:a,wild); test("bot rule, MT5 simple 5m ATR",lambda d,a,v:a,simple)
for s in (.25,.3,.35): test(f"{s} x yesterday's D1 ATR, MT5 simple 5m ATR",lambda d,a,v,s=s:v*s/.35,simple)
