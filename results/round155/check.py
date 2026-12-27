"""Own-code second calculation on gold: zones, first touch, shift, literal trades. Plain loops, nothing imported from the engines."""
import pickle
from pathlib import Path
import numpy as np, pandas as pd
D=Path(__file__).parent; ROOT=D.parents[1]
T=pickle.load(open(D/"GOLD.pkl","rb"))
A,Bq="2023-01-01","2024-07-01"
d=pd.read_csv(ROOT/"data/m1/gold_m1.csv",parse_dates=["time"]); d=d[(d.time>="2022-06-01")&(d.time<"2024-07-10")]
ny=d.time.dt.tz_localize("Europe/Athens",ambiguous="NaT",nonexistent="NaT").dt.tz_convert("America/New_York").dt.tz_localize(None)
d=d.assign(ny=ny).dropna(subset=["ny"]).drop_duplicates("ny").set_index("ny").sort_index()
def bars(mn,need):
    g=d.groupby((d.index+pd.Timedelta(hours=7)).floor(f"{mn}min")-pd.Timedelta(hours=7))
    b=g.agg(o=("open","first"),h=("high","max"),l=("low","min"),c=("close","last"),n=("open","size")); b=b[b.n>=need]
    pc=b.c.shift(); tr=pd.concat([b.h,pc],axis=1).max(axis=1)-pd.concat([b.l,pc],axis=1).min(axis=1); b["at"]=tr.rolling(14).mean(); b["fin"]=b.index+pd.Timedelta(minutes=mn); return b
b5=bars(5,2); found=set()
for dr in (1,-1):
    f=b5.copy()
    if dr<0: f=f.assign(o=-b5.o,h=-b5.l,l=-b5.h,c=-b5.c)
    h,l,c,fin,st=f.h.to_numpy(),f.l.to_numpy(),f.c.to_numpy(),f.fin.to_numpy(),f.index.to_numpy()
    sh=[i for i in range(2,len(h)-2) if h[i]>max(h[i-2:i]) and h[i]>=max(h[i+1:i+3])]
    lev=np.full(len(h),np.nan)
    for a,i in enumerate(sh): lev[i+2:(sh[a+1]+2 if a+1<len(sh) else len(h))]=h[i]
    for mn in (30,60,240):
        z=bars(mn,mn//3)
        if dr<0: z=z.assign(o=-z.o,h=-z.l,l=-z.h,c=-z.c)
        O,H,L,C,AT,FN=(z[k].to_numpy() for k in ("o","h","l","c","at","fin"))
        for i in range(14,len(z)-4):
            if not C[i]<O[i]: continue
            j=next((j for j in (i+1,i+2,i+3) if C[j]-H[i]>=1.5*AT[i]),None)
            if j is None: continue
            lo,hi=L[i],H[i]; ex=FN[min(j+200,len(z)-1)]
            k=int(np.searchsorted(st,FN[j]))
            while k<len(h) and fin[k]<=ex and l[k]>hi: k+=1
            if k>=len(h) or fin[k]>ex or c[k]<lo: continue
            for q in range(k+1,min(k+37,len(h)-1)):
                if c[q]<lo: break
                if c[q]>lev[q-1] and c[q-1]<=lev[q-1]: found.add((pd.Timestamp(fin[q]),dr,mn)); break
mine={(pd.Timestamp(t),dd,mn) for t,dd,a,b,e in zip(T.t,T.d,T.SD30m,T.SD1h,T.SD4h) for mn,x in ((30,a),(60,b),(240,e)) if x}
w=lambda s:{x for x in s if pd.Timestamp(A)<=x[0]<pd.Timestamp(Bq)}
# the next traded minute can be later than the candle end (daily break): compare on the last candle before it
mm=d.index.to_numpy(); nx=lambda t:pd.Timestamp(mm[min(np.searchsorted(mm,np.datetime64(t)),len(mm)-1)])
f2={(nx(t),a,b) for t,a,b in w(found)}; m2=w(mine)
print("shifts",A,"to",Bq,": own code",len(f2),"engine",len(m2),"same",len(f2&m2)); print("only own",sorted(f2-m2)[:4],"only engine",sorted(m2-f2)[:4])
# results of the 2R and day-VWAP trades, minute by minute
s=T[(T.t>=A)&(T.t<Bq)&T.rVFa.notna()].sample(120,random_state=1); mi=d; same=0
dd=(mi.index+pd.Timedelta(hours=7)).normalize(); tp=(mi.high+mi.low+mi.close)/3
for _,r in s.iterrows():
    day=(r.t+pd.Timedelta(hours=7)).normalize(); p=mi[(dd==day)&(mi.index<r.t)]; vw=(tp.loc[p.index]*p.tick_volume).sum()/p.tick_volume.sum()
    e=r.t.normalize()+pd.Timedelta(hours=16,minutes=55); e=e+pd.Timedelta(days=1) if r.t>=e-pd.Timedelta(minutes=55) else e
    stop=r.px-r.d*r.dista; w_=mi[(mi.index>=r.t)&(mi.index<e)]; res=None
    for n,(o,h,l) in enumerate(zip(w_.open,w_.high,w_.low)):
        sp=0.3
        if (l<=stop) if r.d>0 else (h+sp>=stop): res="L"; break
        if n and ((h>=vw) if r.d>0 else (l+sp<=vw)): res="W"; break
    if res is None: res="W" if (w_.close.iloc[-1]-r.px)*r.d>0 else "L"
    same+=(res=="W")==(r.rVFa>0) ; assert abs(vw-r.vd)<.02,(vw,r.vd)
print("day VWAP the same in 120 of 120; same winner or loser",same,"of 120")
