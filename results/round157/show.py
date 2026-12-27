import sys; sys.path[:0]=["tools"]
import json,numpy as np,pandas as pd,round157 as R
T=pd.read_pickle("results/round157/US100Cash.pkl"); g=T[(T.tf==5)&(T.p==.35)&(T.kind=="E0")]
def tab(t,v):
    q=pd.DataFrame({"y":t.year,"m":t.month,"v":v}).groupby(["y","m"]).v.agg(["sum","size"]); return {int(y):[[round(q.loc[(y,k),"sum"]),int(q.loc[(y,k),"size"])] if (y,k) in q.index else 0 for k in range(1,13)] for y in sorted(set(t.year))}
b=pd.read_csv("data/backtests/config_team_us100.csv")
print("PUSH",json.dumps(tab(pd.DatetimeIndex(pd.to_datetime(g.day.to_numpy(),unit="D")),(750*g["S2 5"]).to_numpy()),separators=(",",":")))
print("BOT",json.dumps(tab(pd.DatetimeIndex(pd.to_datetime(b.close_time)),(750*b.pnl/b.risk_amount).to_numpy()),separators=(",",":")))
m=R.M("US100Cash"); S={d:(a,e,O,q) for d,a,e,O,q in R.sessions(m,570)}; B=R.candles(m,5,0)
for day in ("2026-11-19","2026-11-24"):
    D=int((pd.Timestamp(day)-pd.Timestamp(0)).days); a,e,O,q=S[D]; r=g[g.day==D].iloc[0]; px=m.o[int(r.j)]+(m.sp[int(r.j)] if r.d>0 else 0)
    i,z=np.searchsorted(B["end"],D*1440+575),np.searchsorted(B["end"],D*1440+956)
    print(day,"open",O,"adr",round(q),"push",round(.35*q),"side",r.d,"entry",px,"at",m.t[int(r.j)]%1440,"stopD",round(r.DS2,1),"R",r["S2 5"]); print([[round(float(B[k][x])) for k in "OHLC"] for x in range(i,z)])
