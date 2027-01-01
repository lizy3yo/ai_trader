"""Round 167: old scalp tests at Exness-like costs. Plan: results/ROUND167_PLAN.md
    python tools/round167.py setup                     make the work copies (hard links to the price files)
    python tools/round167.py run A|B [-g] script args  run one old program there (-g: program adds $0.07 on gold by itself)"""
import os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; WORK=Path(os.environ.get("R167_WORK",r"C:\Users\User\AppData\Local\Temp\claude\s\319411414652\scratchpad\r167"))
HOOK='''
import os
if os.environ.get("EXN"):
    import numpy as np,pandas as pd,multiprocessing as mp,multiprocessing.pool,multiprocessing.context as cx
    from pathlib import Path
    GP,BP=3550.,90000.
    K={"A":{"gold":.11/GP,"fx":7e-5,"btcusd":6/BP},"B":{"gold":.19/GP,"fx":9e-5,"btcusd":12/BP}}[os.environ["EXN"]]
    FX=("eurusd","gbpusd","usdjpy","usdchf","usdcad","audusd","nzdusd"); LESS=.07 if os.environ.get("EXN_G") else 0.
    def cost(s,c):
        k=K["fx"] if s in FX else K.get(s)
        return None if k is None else np.maximum(k*c-(LESS if s=="gold" else 0),c*1e-7)
    _r=pd.read_csv
    def read_csv(f,*a,**k):
        n=Path(str(f)).name.lower()
        if not n.endswith("_m1.csv"): return _r(f,*a,**k)
        s=n[:-7]; uc=k.get("usecols"); drop=False
        if uc is not None and "spread" in uc and "close" not in uc: k["usecols"]=list(uc)+["close"]; drop=True
        d=_r(f,*a,**k)
        if "spread" in d:
            v=cost(s,d["close"].to_numpy(float))
            if v is not None:
                import json; q=Path(str(f)).resolve().parent; q=q if (q/f"{s}_econ.json").exists() else q.parent; p=float(json.loads((q/f"{s}_econ.json").read_text())["point"]); d["spread"]=v/p
        return d.drop(columns="close") if drop else d
    pd.read_csv=read_csv
    _l=np.load
    def load(f,*a,**k):
        z=_l(f,*a,**k); p=Path(str(f))
        if p.parent.name!="ticks": return z
        z=dict(z); v=cost(p.name.split("_")[0].lower(),(z["bid"]+z["ask"])/2)
        if v is not None: m=(z["bid"]+z["ask"])/2; z["bid"],z["ask"]=m-v/2,m+v/2
        return z
    np.load=load
    N=int(os.environ.get("EXN_P","2")); _p=cx.BaseContext.Pool
    def Pool(self,processes=None,*a,**k): return _p(self,min(processes or N,N),*a,**k)
    cx.BaseContext.Pool=Pool; mp.Pool=mp.get_context().Pool
'''
if sys.argv[1]=="setup":
    for v in "AB":
        w=WORK/v; (w/"hook").mkdir(parents=True,exist_ok=True); (w/"results").mkdir(exist_ok=True); (w/"hook/sitecustomize.py").write_text(HOOK)
        shutil.copytree(ROOT/"tools",w/"tools",dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__"))
        for p in ROOT.glob("*.py"): shutil.copy2(p,w/p.name)
        for p in ROOT.iterdir():
            if p.is_dir() and (p/"__init__.py").exists() and p.name!="tools": shutil.copytree(p,w/p.name,dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__"))
        for s in ("","m1","ticks"):
            (w/"data"/s).mkdir(parents=True,exist_ok=True)
            for p in (ROOT/"data"/s).iterdir():
                if p.is_file() and p.suffix in(".csv",".json",".npz") and not (w/"data"/s/p.name).exists(): os.link(p,w/"data"/s/p.name)
else:
    v,rest=sys.argv[2],sys.argv[3:]; g=rest[0]=="-g"; rest=rest[g:]; w=WORK/v; (w/"results"/Path(rest[0]).stem).mkdir(exist_ok=True)
    e=dict(os.environ,EXN=v,PYTHONPATH=str(w/"hook"),PYTHONIOENCODING="utf-8",OPENBLAS_NUM_THREADS="1"); e.pop("EXN_G",None)
    if g: e["EXN_G"]="1"
    sys.exit(subprocess.run([sys.executable,*([str(w/"tools"/rest[0])]+rest[1:])],cwd=w,env=e).returncode)
