"""Write config_analyst_btc / _eth.yaml from the bold configs (only the strategy, magic, stop and journal differ)."""
import re
from pathlib import Path
import yaml


def sub(t, pat, rep):
    t, n = re.subn(pat, lambda _: rep, t, count=1, flags=re.M)
    assert n == 1, pat
    return t


for i, (c, coin) in enumerate((("btc", "Bitcoin"), ("eth", "Ethereum")), 1):
    t = Path(f"config_bold_{c}_kelt.yaml").read_text(encoding="utf-8")
    t = f"""# ============================================================
# ANALYST bot {i} of 2: {coin}, re-checks the market at every 4-hour close (H4)
# Asks 10 trend questions. Buys when all 10 say up, sells once no more than half do. Longs only.
# DEMO ONLY. Risks 2% of the WHOLE account balance per trade. Loses about 2 of 3 trades.
# Same Bitcoin / Ethereum trends as the Keltner, risk-taker and bold bots: run one of them, not several.
# Plan + results: results/ROUND112_PLAN.md. Start both with run_analyst.bat.
# ============================================================

""" + t[t.index("mt5:"):]
    t = sub(t, r"^magic:.*$", f"magic: {620120 + i}            # unique - never share a magic between configs")
    t = sub(t, r"^  base_risk_pct:.*$", "  base_risk_pct: 2.0      # the standard 2% level")
    t = sub(t, r"^  daily_loss_limit:.*$", "  daily_loss_limit: 165.0      # 10% of $1,650, this bot only")
    t = sub(t, r"^  atr_sl_mult:.*$", "  atr_sl_mult: 3.0        # backup stop on the broker's server")
    t = sub(t, r"^  atr_period:.*$", "  atr_period: 14")
    t = sub(t, r"^  atr_tp_mult:.*$", "  atr_tp_mult: 50.0       # effectively no target: the votes decide the exit")
    t = sub(t, r"^  db_path:.*$", f'  db_path: "data/trades_analyst_{c}.db"')
    t = sub(t, r"^  csv_path:.*$", f'  csv_path: "data/trades_analyst_{c}.csv"')
    t = sub(t, r'  name: "lt_bold"\n  params:\n(?:    .*\n)+', '  name: "lt_analyst"\n  params:\n'
            "    enter: 1.0            # all 10 votes up\n    leave: 0.0            # out when no more than half still say up\n")
    Path(f"config_analyst_{c}.yaml").write_text(t, encoding="utf-8")
    y = yaml.safe_load(t)
    print(y["symbol"], y["magic"], y["strategy"], y["risk"])
