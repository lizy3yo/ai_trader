import sys, json, itertools; sys.path.insert(0,"results/round159"); from small import *
N=(0,1,2,3,4,6,7,8,9); out=[]
def boot(ns,cap):
    """chance of ever being down 50% of the start within 3 years, months of 2017-26 drawn at random in blocks of 3"""
    m=M[ns].to_numpy(); r=np.random.default_rng(1); i=(r.integers(0,len(m)-2,(20000,12))[:,:,None]+np.arange(3)).reshape(20000,-1); e=np.cumsum(m[i],1); return 100*(e.min(1)<=-cap/2).mean()
M={}
def month(ns):
    rows=[]; live={}
    for h0,h1,s,d,g,v,wv,r in TR:
        if g not in ns: continue
        live[s]=[q for q in live.get(s,[]) if q[0]>h0]
        if any(q[1]!=d for q in live[s]): continue
        live[s].append((h1,d)); rows.append((G0[min(h1,len(G0)-1)].to_period("M"),r*risk[g][0]))
    t=pd.DataFrame(rows,columns=["m","p"]).groupby("m").p.agg(["sum","size"]).reindex(pd.period_range("2017-01","2026-11",freq="M"),fill_value=0); M[ns]=t["sum"]; return t
for cap in (200,300,500,700,1000,1400,2000,2600):
    best=[]
    for k in range(1,10):
        for ns in itertools.combinations(N,k):
            if max(risk[n][0] for n in ns)>.03*cap: continue
            best.append(ns)
    ns=max(best,key=len); a=stats(ns); month(ns)                      # everything whose usual smallest trade is at most 3%
    print(f"${cap}: {', '.join(Y.NAMES[n] for n in ns)} | month avg ${a[0]:.0f} since 2025 ${a[1]:.0f} | drop ${a[2]:.0f} = {100*a[2]/cap:.0f}% | worst month ${a[3]:.0f} | up {a[4]:.0f}% | trades {a[5]:.0f} | half gone within 3 years {boot(ns,cap):.1f}%")
for cap,ns in ((500,(2,4,6,8)),(500,(2,4,6,7,8)),(1000,(1,2,3,4,6,8)),(1000,(1,2,3,4,6,7,8)),(2600,N)):
    a=stats(ns); t=month(ns); print(cap,[Y.NAMES[n] for n in ns],[round(x) for x in a],"half gone %.1f%%"%boot(ns,cap)); print(json.dumps({y:[[round(t["sum"][f"{y}-{m:02d}"]),int(t["size"][f"{y}-{m:02d}"])] for m in range(1,13) if (y,m)!=(2026,12)] for y in range(2017,2027)},separators=(",",":")))
