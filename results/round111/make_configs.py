"""Write the six config_bold_*.yaml files from the round 110 risk configs. Usage: make_configs.py RISK_PCT"""
import re, sys
from pathlib import Path
import yaml
risk, i = float(sys.argv[1]), 0
what = {"kelt": "momentum push (close above EMA24 + 2 ATR)", "brk": "20-day breakout", "spike": "spike chase (one bar up more than 2 ATR)"}
def sub(t, pat, rep):
    t, n = re.subn(pat, lambda _: rep, t, count=1, flags=re.M); assert n == 1, pat
    return t
for c, coin in (("btc", "Bitcoin"), ("eth", "Ethereum")):
    for e in what:
        i += 1
        t = Path(f"config_risk_{c}.yaml").read_text(encoding="utf-8")
        t = f"""# ============================================================
# BOLD bot {i} of 6: {coin} {what[e]}, H4
# Tight 1-ATR stop, jumps back in up to 5 times while the trend holds, no profit target.
# DEMO ONLY. Risks {risk:g}% of the WHOLE account balance per trade. Loses about 3 of 4 trades by design.
# Plan + results: results/ROUND111_PLAN.md. Start all six with run_bold.bat.
# ============================================================

""" + t[t.index("mt5:"):]
        t = sub(t, r"^magic:.*$", f"magic: {620110 + i}            # unique - never share a magic between configs")
        t = sub(t, r"^  base_risk_pct:.*$", f"  base_risk_pct: {risk}      # level chosen in round 111")
        t = sub(t, r"^  max_risk_pct:.*$", f"  max_risk_pct: {risk}")
        t = sub(t, r"^  atr_sl_mult:.*$", "  atr_sl_mult: 1.0          # tight stop")
        t = sub(t, r"^  db_path:.*$", f'  db_path: "data/trades_bold_{c}_{e}.db"')
        t = sub(t, r"^  csv_path:.*$", f'  csv_path: "data/trades_bold_{c}_{e}.csv"')
        t = sub(t, r'  name: "lt_keltner"\n  params:\n(?:    .*\n)+', f'  name: "lt_bold"\n  params:\n    entry: {e}\n    n: 24                 # EMA(24) trend line, also the exit\n'
                "    k: 2.0                # strength in ATR (kelt, spike)\n    bars: 120             # 20 days of H4 bars (brk)\n    tries: 5              # jumps back in after a stop-out\n")
        Path(f"config_bold_{c}_{e}.yaml").write_text(t, encoding="utf-8")
        y = yaml.safe_load(t); print(y["symbol"], y["magic"], y["strategy"], y["risk"]["base_risk_pct"])
