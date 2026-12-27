import pandas as pd, numpy as np, sys
d=pd.concat([pd.read_pickle(f"results/round160/r{i}.pkl") for i in range(int(sys.argv[1]))]); key=["mix","sc","fmix","fsc"]
def st(g):
    p=g.res=="pass"; f=g.res=="fail"; return "3m %.0f 6m %.0f 12m %.0f fail %.0f mid %.1f | lost after %.0f | kept 6m %.0f 12m avg %.0f mid %.0f 24m avg %.0f mid %.0f | $287 paid by month %.0f in %.0f%% | nothing at 12m %.0f%%"%(100*(p&(g.mo<=3)).mean(),100*(p&(g.mo<=6)).mean(),100*(p&(g.mo<=12)).mean(),100*f.mean(),g.mo[p].median(),100*(g.how[p]=="lost").mean() if p.any() else 0,g.k6.mean(),g.k12.mean(),g.k12.median(),g.k24.mean(),g.k24.median(),g.grow.median(),100*g.grow.notna().mean(),100*(g.k12<0).mean())
for a,g in d.groupby("acc",sort=False):
    z=g[g.slip==0]; e=z[z.d0<2191]
    if "exam only" in a:
        s=e.groupby(key).apply(lambda q:((q.res=="pass")&(q.mo<=12)).mean()-(q.res=="fail").mean(),include_groups=False)
    else: s=e.groupby(key).k12.mean()
    for t in s.sort_values(ascending=False).index[:1]:
        f=lambda q:q[(q[key]==list(t)).all(axis=1)]
        print("\n##",a,"PICK",t); print("  17-22 ",st(f(e))); print("  23-   ",st(f(z[z.d0>=2191]))); print("  worse05",st(f(g[(g.slip==.05)&(g.d0>=2191)]))); print("  worse15",st(f(g[(g.slip==.15)&(g.d0>=2191)])))
