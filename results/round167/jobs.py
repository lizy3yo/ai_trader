"""python results/round167/queue.py A 3 name ...   runs the named jobs, 3 at a time, longest waiting first"""
import os,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
FX="EURUSD GBPUSD USDJPY USDCHF USDCAD AUDUSD NZDUSD".split(); M=["GOLD",*FX,"BTCUSD"]
J={"r164":"-g round164.py","r163":"-g round163.py run","r166h":"-g round166.py history","r165h":"-g round165.py history","r146":"-g round146.py 5m 15m","r92":"round92.py","r93":"round93.py","r77":"round77.py","r68":"round68.py trade",
"r104":"round104.py fresh","r102":"round102.py fresh","r5":"intraday_r5.py","r6":"intraday_r6.py","goldweb":"gold_web.py","ticksearch":"tick_search.py","tickscalp":"tick_scalper_test.py",
"r141a":"round141.py GOLD 1 2","r141b":"round141.py GOLD 3 4 5","r141c":"round141.py EURUSD 5","r141d":"round141.py BTCUSD 5"}
for s in ("GOLD","EURUSD","BTCUSD"): J["r148"+s]=f"round148.py {s}"
for s in M: J["s3"+s]=f"scalp_search3.py trades {s}"; J["r162"+s]=f"-g round162.py {s}"
for s in ("GOLD","EURUSD","GBPUSD","BTCUSD"): J["r152"+s]=f"-g round152.py {s}"; J["r155"+s]=f"-g round155.py {s}"; J["r156"+s]=f"-g round156.py {s} 5m,15m"
v,n=sys.argv[1],int(sys.argv[2]); names=[k for a in sys.argv[3:] for k in J if k==a or (a.endswith("*") and k.startswith(a[:-1]))]
def go(k):
    t=time.time()
    with open(f"results/round167/log/{v}_{k}.txt","w",encoding="utf-8") as f: c=subprocess.run([sys.executable,"tools/round167.py","run",v,*J[k].split()],stdout=f,stderr=subprocess.STDOUT).returncode
    print(v,k,"exit",c,round(time.time()-t),"s",flush=True)
with ThreadPoolExecutor(n) as p: list(p.map(go,names))
