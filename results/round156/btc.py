"""Bitcoin: plain gap with the 4h trend (the trader's 'nope' case). python btc.py SYM shift | luck"""
import sys; from pathlib import Path
SYM,MODE=sys.argv[1:3]; ROOT=Path(__file__).resolve().parents[2]; sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"results/round156")]
import numpy as np, pandas as pd, itertools, pickle
if MODE=="luck":
    sys.argv=["x",SYM]; import read as Rd; Rd.D=ROOT/"results/round156/fix"; rows=[]
    for tf,T in Rd.load(SYM).items():
        for st,near,leg,ent,tr,hr in itertools.product((0,1,2),(0,1),(0,1),"LMC",("none","4h","against"),("all","3-10")):
            if st==0 and near: continue
            q=Rd.pick(T,near,leg,ent,tr,hr,st); wk=((pd.DatetimeIndex(q.t)-pd.Timestamp("2014-01-05")).days//7).to_numpy()
            for s,tp in itertools.product("OG",(1,2,3,5)):
                k=Rd.book(q.j.to_numpy(),q[f"x{s}{tp}"].to_numpy()); r=q[f"r{s}{tp}"].to_numpy()[k]
                if len(k)>=100: rows.append((wk[k],r))
    t=np.array([r.mean()/r.std()*len(r)**.5 for _,r in rows]); W=max(w.max() for w,_ in rows)+1; A=np.array([np.bincount(w,r-r.mean(),W)/(r.std()*len(r)**.5) for w,r in rows]); rng=np.random.default_rng(1)
    b=(A@rng.choice((-1,1),(W,2000))).max(0); print(f"{SYM}: {len(rows)} versions, best t {t.max():.2f}, luck as high in {100*(b>=t.max()).mean():.0f}%, middle {np.median(b):.2f}")
else:
    sys.argv=["x",SYM,"1h"]; import round156 as G; sys.argv=["x",SYM]; import read as Rd
    U=G.U; W=U.World(SYM); m=W.m; base=U.bars; G.OUT=ROOT/"results/round156/fix/tmp"; G.OUT.mkdir(exist_ok=True)
    for sh in (0,10,20,30,40,50):
        def bars(mm,mins,need,sh=sh):
            if sh==0: return base(mm,mins,need)
            key=((mm.t+np.timedelta64(420-sh,"m")).astype("datetime64[m]").astype("int64")//mins); cut=np.flatnonzero(np.r_[True,key[1:]!=key[:-1]]); end=np.r_[cut[1:],mm.n]
            H,L,C=np.maximum.reduceat(mm.h,cut),np.minimum.reduceat(mm.l,cut),mm.c[end-1]; k=(end-cut)>=need; cut,end,H,L,C=cut[k],end[k],H[k],L[k],C[k]; pc=np.r_[np.nan,C[:-1]]
            return dict(cut=cut,end=end,H=H,L=L,C=C,nb=len(C),atr=pd.Series(np.fmax(H,pc)-np.fmin(L,pc)).rolling(14).mean().to_numpy())
        G.U.bars=bars; T=G.run(W,"1h")
        for tp in (2,5):
            q=Rd.pick(T,0,0,"L","4h","all",0); k=Rd.book(q.j.to_numpy(),q[f"xO{tp}"].to_numpy()); q=q.iloc[k]; v=750*q[f"rO{tp}"].to_numpy(); s=Rd.stat(v,np.digitize(pd.DatetimeIndex(q.t).year,[2023,2025]),112)
            print(f"{SYM} 1h start +{sh:02d} {tp}R: {s['n']} trades {s['win']:.0f}% ${s['usd']:,.0f} drop {s['dd']:,.0f} | {s['p1']:,.0f} {s['p2']:,.0f} {s['p3']:,.0f}",flush=True)
        if sh==0:
            B4=W.B4; E4=np.where((B4["C"]>B4["E"][200])&(B4["E"][20]>B4["E"][50]),1,np.where((B4["C"]<B4["E"][200])&(B4["E"][20]<B4["E"][50]),-1,0)); b=base(m,60,20); e=b["end"][:-1]; tr=E4[np.maximum(np.searchsorted(B4["end"],e,"right")-1,0)]; yr=pd.DatetimeIndex(m.t[e]).year.to_numpy(); at=b["atr"][:-1]; rng=np.random.default_rng(3); res=[]
            for d,t,dist0,j0 in zip(q.d,q.t,q.distO,q.j):
                z=np.flatnonzero((yr==pd.Timestamp(t).year)&(tr==d)&np.isfinite(at)); a0=at[max(np.searchsorted(e,j0,"right")-1,0)]
                for i in rng.choice(z,4):
                    j=int(e[i]); px=m.o[j]+(m.sp[j] if d>0 else 0); res.append(750*G.multi(m,j,px,d,dist0/a0*at[i],max(int(np.searchsorted(m.t,m.t[j]+np.timedelta64(30,"D"))),j+1))[5][0])
            res=np.array(res).reshape(-1,4); sim=[res[range(len(q)),rng.integers(0,4,len(q))].mean() for _ in range(3000)]; print(f"   5R: real ${v.mean():.0f} a trade, random with the same trend, year and stop ${res.mean():.0f}; beats {100*(v.mean()>np.array(sim)).mean():.0f}%",flush=True)
