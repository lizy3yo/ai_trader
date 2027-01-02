"""Second, plain candle-by-candle code for the same rule (own EMA, own swing, own exit loop on minutes)."""
import sys,json; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round162 as Z
def go(sym,tf,mi,RR,frm,to,trend):
    m=Z.M(sym); T=pd.read_pickle(f"results/round168/{sym}_{tf}.pkl"); T=T[(T.t>=frm)&(T.t<to)]; T=T[T.trend] if trend else T
    b=m.bars(mi,1,(8,13)); C,H,L,E=b["C"],b["H"],b["L"],b["end"]; n=len(C); e={}
    for k in (8,13,21):
        v=np.empty(n); v[0]=C[0]; a=2/(k+1)
        for i in range(1,n): v[i]=v[i-1]+a*(C[i]-v[i-1])
        e[k]=v
    got={}
    for i in range(300,n-1):
        t=m.t[min(E[i],m.n-1)]
        if t<np.datetime64(frm) or t>=np.datetime64(to): continue
        for d in (1,-1):
            f=lambda q: d*(e[8][q]-e[13][q])>0 and d*(e[8][q]-e[21][q])>0
            if not(f(i) and not f(i-1)): continue
            j=E[i]; o=m.o[j]; s=None; cnt=0
            for c in range(i-3,3,-1):
                X=(L if d>0 else -H)
                if X[c]==min(X[c-3:c+4]):
                    cnt+=1
                    if X[c]<o*d: s=X[c]-.1*b["atr"][i]; break
                    if cnt>=20: break
            if s is None: continue
            p=o+(m.sp[j] if d>0 else 0); D=max(p*d-s,.5*b["atr"][i]); st=p-d*D; tp=p+d*RR*D; x=j; r=None
            while x<m.n-1 and m.t[x]<m.t[j]+30*Z.D1:
                a=m.sp[x] if d<0 else 0; lo,hi,op=m.l[x]+a,m.h[x]+a,m.o[x]+a
                if (lo<=st if d>0 else hi>=st): r=(st if x==j else min(st,op) if d>0 else max(st,op)); break
                if x>j and (hi>=tp if d>0 else lo<=tp): r=(max(tp,op) if d>0 else min(tp,op)); break
                x+=1
            if r is None: r=m.o[x]+(m.sp[x] if d<0 else 0)
            got[(j,d)]=((r-p)*d+(m.cum[m.rk[x]]-m.cum[m.rk[j]])*(m.lng if d>0 else m.sht)*p/m.ref-(.07 if sym=='GOLD' else 0))/D
    K=f"{RR}R"; A={(j,d):v for j,d,v in zip(T.j,T.d,T[K])}; same=set(A)&set(got) if not trend else set(A)
    df=np.array([got.get(k,np.nan)-A[k] for k in same]); print(sym,tf,K,"signals tool",len(A),"second code",len(got),"shared",len(same),"missing",int(np.isnan(df).sum()),"| result differs >0.05R (swap in both):",int((np.abs(df)>.05).sum()),"mean",np.nanmean([A[k] for k in same]).round(3),np.nanmean([got.get(k,np.nan) for k in same]).round(3),flush=True)
if __name__=="__main__":
    a=sys.argv; go(a[1],a[2],int(a[3]),int(a[4]),a[5],a[6],int(a[7]))
