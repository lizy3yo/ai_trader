"""Write the ten config_day20_*.yaml files (3.5% of the whole account a trade) from the existing bots' configs."""
import re
from pathlib import Path
import yaml

SRC = [("config.yaml", "gold_trend", "Gold trend"), ("config_gold_playbook.yaml", "gold_playbook", "Gold playbook"), ("config_btc_keltner.yaml", "btc", "Bitcoin trend"),
       ("config_eth_keltner.yaml", "eth", "Ethereum trend"), ("config_risk_btc_add.yaml", "btc_add", "Bitcoin add-to-winner"), ("config_risk_eth_add.yaml", "eth_add", "Ethereum add-to-winner"),
       ("config_nq_vbo.yaml", "us100", "US100 breakout"), ("config_spx_vbo.yaml", "us500", "US500 breakout"), ("config_us500_rsi2.yaml", "us500_dip", "US500 dip-buyer"),
       ("config_jp225_pullback.yaml", "jp225", "Japan 225 pullback")]


def sub(t, pat, rep):
    t, n = re.subn(pat, lambda _: rep, t, count=1, flags=re.M)
    assert n == 1, pat
    return t


def main():
    for i, (src, key, name) in enumerate(SRC, 1):
        t = Path(src).read_text(encoding="utf-8")
        t = f"""# ============================================================
# $20-A-DAY set, bot {i} of 10: {name}. DEMO ONLY.
# Same rules as {src}, but risks 3.5% of the WHOLE account balance per trade.
# Do NOT run together with {src} or any other version of this bot: that doubles the bet.
# Plan + results: results/ROUND114_PLAN.md. Start all ten with run_20_a_day.bat.
# ============================================================

""" + t[re.search(r"^mt5:", t, re.M).start():]
        t = sub(t, r"^magic:.*$", f"magic: {620140 + i}            # unique - never share a magic between configs")
        t = re.sub(r"^  compound:.*\n", "", t, flags=re.M)
        t = sub(t, r"^  allocated:.*$", "  allocated: 1650.0")
        t = sub(t, r"^  hard_max:.*$", "  hard_max: 1650.0\n  compound: account     # size off the WHOLE account balance")
        t = sub(t, r"^  base_risk_pct:.*$", "  base_risk_pct: 3.5      # about $58 on $1,650 (round 114)")
        t = sub(t, r"^  max_risk_pct:.*$", "  max_risk_pct: 3.5")
        t = sub(t, r"^  daily_loss_limit:.*$", "  daily_loss_limit: 165.0      # 10% of $1,650, this bot only")
        t = sub(t, r"^  db_path:.*$", f'  db_path: "data/trades_day20_{key}.db"')
        t = sub(t, r"^  csv_path:.*$", f'  csv_path: "data/trades_day20_{key}.csv"')
        Path(f"config_day20_{key}.yaml").write_text(t, encoding="utf-8")
        a, b = yaml.safe_load(Path(src).read_text(encoding="utf-8")), yaml.safe_load(t)
        diff = [f"{s}.{k}" for s in b if isinstance(b[s], dict) for k in b[s] if b[s][k] != a[s].get(k)]
        print(b["symbol"], b["magic"], b["strategy"]["name"], "changed:", diff, "account no. empty:", b["mt5"]["login"] == 0 and not b["mt5"]["password"])


main()
