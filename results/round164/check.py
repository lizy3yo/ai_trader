"""Second, separate calculation: signals from pandas candles, trades minute by minute."""
import sys,pickle; sys.path.insert(0,"tools"); import numpy as np,pandas as pd,round162 as Z
G=pickle.load(open("results/round164/trades.pkl","rb"))[1.,0,0]; m=Z.M("GOLD")
s=pd.DataFrame(dict(o=m.o,h=m.h,l=m.l,c=m.c),index=pd.DatetimeIndex(m.t)); s["row"]=np.arange(len(s))
b=s.resample("5min").agg({"o":"first","h":"max","l":"min","c":"last","row":"last"}).dropna(); a,x,g=(b.c.ewm(span=k,adjust=False).mean() for k in (8,13,21))
up=a>x; full=up&(x>g); dn=a<x; fd=dn&(x<g); S={("A",1):up&~up.shift(1,fill_value=True),("A",-1):dn&~dn.shift(1,fill_value=True),("B",1):full&~full.shift(1,fill_value=True),("B",-1):fd&~fd.shift(1,fill_value=True)}
for (e,d),v in S.items():
    mine=set(b.row[v].astype(int)+1); th=set(G[(G.e==e)&(G.d==d)].j); print(e,d,"theirs",len(th),"found in mine",len(th&mine),"mine",len(mine))
tr=pd.concat([b.h-b.l,(b.h-b.c.shift()).abs(),(b.l-b.c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean(); lk={int(r)+1:k for k,r in enumerate(b.row)}
bad=0;q=G[G.r2.notna()].sample(400,random_state=1); hh,ll,oo,sp=m.h,m.l,m.o,m.sp
for t in q.itertuples():
    k=lk[t.j]; d=t.d; px=oo[t.j]+(sp[t.j] if d>0 else 0); stop=b.l.iloc[k]-tr.iloc[k] if d>0 else b.h.iloc[k]+tr.iloc[k]; D=max((px-stop)*d,.5*tr.iloc[k]); stop=px-d*D; tp=px+2*d*D; r=t.j; out=None
    while out is None:
        if d>0: hs,ht=ll[r]<=stop,hh[r]>=tp and r>t.j
        else: hs,ht=hh[r]+sp[r]>=stop,ll[r]+sp[r]<=tp and r>t.j
        if hs: out=stop if r==t.j else (min(stop,oo[r]) if d>0 else max(stop,oo[r]+sp[r]))
        elif ht: out=max(tp,oo[r]) if d>0 else min(tp,oo[r]+sp[r])
        else: r+=1
    per=(m.lng if d>0 else m.sht)*px/m.ref; v=((out-px)*d+(m.cum[m.rk[r]]-m.cum[m.rk[t.j]])*per-.07)/D; bad+=abs(v-t.r2)>1e-6
print("trades recalculated 400, different",bad)
