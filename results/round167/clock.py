"""Do the tick files and the 1-minute files carry the same clock? Best shift in minutes, per week."""
import glob,sys,numpy as np,pandas as pd
for s in sys.argv[1:]:
    fs=sorted(glob.glob(f"data/ticks/{s}_*.npz")); d=pd.read_csv(f"data/m1/{s}_m1.csv",usecols=["time","open","close"]); d.index=pd.to_datetime(d.time); d=d[d.index>="2026-06-20"]; d=d[~d.index.duplicated()]
    P=[]
    for f in fs: z=np.load(f); x=pd.Series(z["bid"],pd.to_datetime(z["time_msc"],unit="ms")); P.append(x[x>0].resample("1min").first().dropna())
    b=pd.concat(P).sort_index(); b=b[~b.index.duplicated()]; out={}
    for w,g in b.groupby(pd.Grouper(freq="14D")):
        if len(g)<2000: continue
        best=min((float(np.median(np.abs((g.to_numpy()-d.open.reindex(g.index+pd.Timedelta(minutes=k)).to_numpy())[np.isfinite(d.open.reindex(g.index+pd.Timedelta(minutes=k)).to_numpy())]))),k) for k in (list(range(-600,601,60))+[-2,-1,1,2,30,-30])); zero=float(np.nanmedian(np.abs(g.to_numpy()-d.open.reindex(g.index).to_numpy()))); out[str(w.date())]=(best[1],round(best[0],5),round(zero,5))
    print(s,"(minutes to add to the tick clock, gap then, gap with no shift)",out,"| 1m file",d.index[0],d.index[-1],flush=True)
