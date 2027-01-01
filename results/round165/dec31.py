"""Read-only: gold candles and ticks of 31 Dec 2026 from the MT5 that is already open (user: "check them")."""
import MetaTrader5 as mt5,pandas as pd,numpy as np
from datetime import datetime,timezone
assert mt5.initialize(),mt5.last_error()
try:
    n=[s.name for s in mt5.symbols_get() if s.name.upper() in("GOLD","XAUUSD","XAUUSDM","GOLD.","GOLDM#")]; print(n)
    s="GOLD" if "GOLD" in n else n[0]; u=lambda *a:datetime(*a,tzinfo=timezone.utc)
    for tf,k in ((mt5.TIMEFRAME_M1,"m1"),(mt5.TIMEFRAME_M5,"m5"),(mt5.TIMEFRAME_H4,"h4")):
        r=mt5.copy_rates_range(s,tf,u(2026,9,1) if k=="h4" else u(2026,12,28),u(2027,1,2)); d=pd.DataFrame(r); d["time"]=pd.to_datetime(d.time,unit="s"); d.to_csv(f"results/round165/dec31_{k}.csv",index=False); print(k,len(d),d.time.min(),d.time.max())
    t=mt5.copy_ticks_range(s,u(2026,12,30,8),u(2027,1,1,0),mt5.COPY_TICKS_INFO); np.savez_compressed("results/round165/dec31_ticks.npz",time_msc=t["time_msc"],bid=t["bid"],ask=t["ask"]); print("ticks",len(t),pd.Timestamp(t["time_msc"][0],unit="ms"),pd.Timestamp(t["time_msc"][-1],unit="ms"))
finally: mt5.shutdown()
