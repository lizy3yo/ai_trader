"""The trader's own gold sell. Labels over 4 frames: 9.819 = 0.229%, 7.836 = 0.183%, 6.205 = 0.145%, 5.916 = 0.138% -> price about 4,278 to 4,294.
From the drawing (262 px = 9.819): gap about 0.8 thick, swing high 0.9 below the gap, first low 10.3 below the entry, lowest low 13.4 below, then 3R reached."""
import pickle, pandas as pd, numpy as np
from pathlib import Path
D=Path(__file__).parent
m=pd.read_csv(D.parents[1]/"data/gold_m1.csv",parse_dates=["time"]) if False else None
for tf in ("1m","3m","5m","15m","30m"):
    f=D/f"GOLD_{tf}.pkl"
    T=pickle.load(open(f,"rb")); q=T[(T.d==-1)&(T.ent=="L")&T.px.between(4262,4310)]
    z=q[q.distO.between(8.6,11)]; z=z.assign(gap=(z.bot-z.top),under=z.top-z.liq)
    print(tf,"sells near 4,285: full",(q.state==2).sum(),"| stop 8.6 to 11:"); print(z[["t","state","px","distO","gap","under","rO2","rO3"]].round(2).to_string(index=False))
