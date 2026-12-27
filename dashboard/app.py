"""Trading dashboard: accounts, bot control, backtested strategies and live results.

    python -m dashboard.app        (or run_dashboard.bat)  ->  http://127.0.0.1:8765

Local only (binds to 127.0.0.1). The dashboard never places orders itself; trades are
placed only by the bot processes you start from it.
"""
from __future__ import annotations

import argparse
from functools import wraps

import pandas as pd
from flask import Flask, Response, abort, jsonify, render_template, request

from . import accounts, analytics, bots, invest, mt5_service, registry

app = Flask(__name__, static_folder="static", template_folder="templates")
app.json.sort_keys = False
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0


@app.context_processor
def asset_version():
    import os
    static = os.path.join(app.root_path, "static")
    return {"v": int(max(os.path.getmtime(os.path.join(static, f)) for f in os.listdir(static)))}


def magics() -> dict[int, str]:
    return {registry.base_settings(s["key"])["magic"]: s["key"] for s in registry.STRATEGIES}


def sizing_base(key: str, saved: dict | None, acc: dict) -> float | None:
    """What the bot really sizes from: the live balance (or equity, if lower) when its config says
    compound: account, else the capital saved for the account. Same rule as RiskManager.bot_equity."""
    if saved is None:
        return None
    if acc.get("connected") and registry.base_settings(key)["whole_account"]:
        return min(float(acc["balance"]), float(acc["equity"]))
    return float(saved["capital"])


def other_set_running(set_key: str, st: dict) -> str | None:
    """Name of another set with running bots. Two sets together would double the same bets, except a set marked "beside"."""
    beside = {k for k, s in registry.SET_BY_KEY.items() if s.get("beside")}
    if set_key in beside:
        return None
    return next((s["set_name"] for s in registry.STRATEGIES if s["set"] not in beside | {set_key} and st[s["key"]]["running"]), None)


def local_only(f):
    """Write actions: JSON body + same-origin only (blocks cross-site form posts)."""
    @wraps(f)
    def wrapper(*a, **kw):
        origin = request.headers.get("Origin")
        if origin and not origin.startswith(("http://127.0.0.1", "http://localhost")):
            abort(403)
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and not request.is_json:
            abort(415)
        return f(*a, **kw)
    return wrapper


def fail(msg: str, code: int = 400):
    return jsonify({"ok": False, "error": msg}), code


# ---------------------------------------------------------------- pages

@app.get("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------- live state

@app.get("/api/state")
def state():
    acc = mt5_service.account()
    saved = accounts.sync_from_terminal(acc)
    st = bots.status()
    mg = magics()
    pos = mt5_service.positions(mg) if acc.get("connected") else []
    rows = []
    for s in registry.STRATEGIES:
        b = st[s["key"]]
        bs = registry.base_settings(s["key"])
        my_pos = [p for p in pos if p["bot"] == s["key"]]
        capital = sizing_base(s["key"], saved, acc)
        rows.append({
            "key": s["key"], "set": s["set"], "set_name": s["set_name"],
            "name": s["name"], "symbol": s["symbol"], "timeframe": s["timeframe"],
            "style": s["style"], "status": s["status"], "min_capital": s["min_capital"],
            "risk_pct": bs["risk_pct"],
            "risk_per_trade": round(capital * bs["risk_pct"] / 100, 2) if capital else None,
            "tradable": capital is not None and capital >= s["min_capital"],
            **b,
            "account_mismatch": bool(b.get("running") and b.get("login") and acc.get("connected")
                                     and int(b["login"]) != int(acc["login"])),
            "positions": len(my_pos), "floating": round(sum(p["profit"] for p in my_pos), 2),
        })
    return jsonify({
        "mt5": acc, "account": saved, "sets": registry.SETS, "bots": rows, "positions": pos,
        "today_realized": mt5_service.today_realized(mg) if acc.get("connected") else 0.0,
        "server_time": mt5_service.server_time() if acc.get("connected") else None,
    })


# ---------------------------------------------------------------- accounts

@app.get("/api/accounts")
def list_accounts():
    acc = mt5_service.account()
    accounts.sync_from_terminal(acc)
    return jsonify({"accounts": accounts.all_accounts(), "current": acc.get("login")})


@app.post("/api/accounts")
@local_only
def add_account():
    d = request.get_json(silent=True) or {}
    try:
        login, server = int(d["login"]), str(d["server"]).strip()
        capital = float(d.get("capital") or 0)
    except (KeyError, ValueError, TypeError):
        return fail("Login (number), server and capital are required")
    if not server or capital <= 0:
        return fail("Server and a capital above 0 are required")
    row = accounts.upsert(login, server=server, label=(d.get("label") or f"Account {login}").strip(),
                          capital=capital, type=d.get("type") or "UNVERIFIED")
    return jsonify({"ok": True, "account": row})


@app.patch("/api/accounts/<int:login>")
@local_only
def edit_account(login: int):
    if accounts.get(login) is None:
        return fail("Unknown account", 404)
    d = request.get_json(silent=True) or {}
    fields = {}
    if "label" in d:
        fields["label"] = str(d["label"]).strip() or f"Account {login}"
    if "capital" in d:
        try:
            cap = float(d["capital"])
        except (ValueError, TypeError):
            return fail("Capital must be a number")
        if cap <= 0:
            return fail("Capital must be above 0")
        running = [k for k, v in bots.status().items() if v["running"] and v.get("login") == login]
        if running:
            return fail("Stop this account's bots before changing its capital")
        fields["capital"] = cap
    return jsonify({"ok": True, "account": accounts.upsert(login, **fields)})


@app.delete("/api/accounts/<int:login>")
@local_only
def delete_account(login: int):
    if mt5_service.account().get("login") == login:
        return fail("This account is logged in now; switch to another account first")
    accounts.remove(login)
    return jsonify({"ok": True})


@app.post("/api/accounts/<int:login>/switch")
@local_only
def switch(login: int):
    row = accounts.get(login)
    if row is None:
        return fail("Unknown account", 404)
    running = [k for k, v in bots.status().items() if v["running"]]
    if running:
        return fail("Stop all bots before switching accounts (MT5 runs one account at a time)")
    ok, msg = mt5_service.switch_account(login, row["server"])
    if ok:
        accounts.sync_from_terminal(mt5_service.account())
    return jsonify({"ok": ok, "message": msg}) if ok else fail(msg)


# ---------------------------------------------------------------- bot control

def _start_checks(confirm: str | None, set_key: str):
    acc = mt5_service.account()
    if not acc.get("connected"):
        return None, None, "MetaTrader 5 is not connected"
    if not acc.get("algo_allowed"):
        return None, None, "Algo trading is switched off in MT5 (enable 'Algo Trading' in the toolbar)"
    saved = accounts.sync_from_terminal(acc)
    if acc["type"] == "REAL" and str(confirm or "").strip() != str(acc["login"]):
        return None, None, "Real-money account: type the account number to confirm"
    if acc["type"] != "DEMO" and registry.SET_BY_KEY[set_key]["demo_only"]:
        return None, None, f"{registry.SET_BY_KEY[set_key]['name']} is for demo accounts only"
    other = other_set_running(set_key, bots.status())
    if other:
        return None, None, f"Stop the {other} bots first: two sets together would double the same bets"
    return acc, saved, None


@app.post("/api/bots/<key>/start")
@local_only
def start_bot(key: str):
    if key not in registry.BY_KEY:
        return fail("Unknown bot", 404)
    acc, saved, err = _start_checks((request.get_json(silent=True) or {}).get("confirm"), registry.BY_KEY[key]["set"])
    if err:
        return fail(err)
    cap = float(saved["capital"])
    if sizing_base(key, saved, acc) < registry.BY_KEY[key]["min_capital"]:
        return fail(f"Needs at least ${registry.BY_KEY[key]['min_capital']:,} for the broker's minimum lot")
    ok, msg = bots.start(key, acc["login"], cap)
    return jsonify({"ok": ok, "message": msg}) if ok else fail(msg)


@app.post("/api/bots/<key>/stop")
@local_only
def stop_bot(key: str):
    if key not in registry.BY_KEY:
        return fail("Unknown bot", 404)
    ok, msg = bots.stop(key)
    return jsonify({"ok": ok, "message": msg}) if ok else fail(msg)


@app.post("/api/bots/start-all")
@local_only
def start_all():
    """Start every bot of one set (body: {"set": key})."""
    d = request.get_json(silent=True) or {}
    set_key = d.get("set")
    if set_key not in registry.SET_BY_KEY:
        return fail("Unknown bot set", 404)
    acc, saved, err = _start_checks(d.get("confirm"), set_key)
    if err:
        return fail(err)
    cap = float(saved["capital"])
    st = bots.status()
    results = []
    for s in registry.in_set(set_key):
        if st[s["key"]]["running"]:
            results.append({"key": s["key"], "ok": True, "message": "already running"})
        elif sizing_base(s["key"], saved, acc) < s["min_capital"]:
            results.append({"key": s["key"], "ok": False, "message": f"needs ${s['min_capital']:,}"})
        else:
            ok, msg = bots.start(s["key"], acc["login"], cap)
            results.append({"key": s["key"], "ok": ok, "message": msg})
    return jsonify({"ok": True, "results": results})


@app.post("/api/bots/stop-all")
@local_only
def stop_all():
    results = []
    for k, v in bots.status().items():
        if v["running"]:
            ok, msg = bots.stop(k)
            results.append({"key": k, "ok": ok, "message": msg})
    return jsonify({"ok": True, "results": results})


@app.get("/api/bots/<key>/log")
def bot_log(key: str):
    if key not in registry.BY_KEY:
        abort(404)
    st = bots.status()[key]
    login = st.get("login") or mt5_service.account().get("login")
    text = bots.tail(bots.log_path(login, key)) if login else ""
    if not text and st.get("source") == "launcher":
        text = "This bot was started from a .bat launcher; its output is in that console window."
    return jsonify({"key": key, "log": text or "No log yet."})


# ---------------------------------------------------------------- analytics

@app.get("/api/backtest")
def backtest():
    try:
        capital = float(request.args.get("capital", 0))
    except ValueError:
        capital = 0
    if capital <= 0:
        saved = accounts.sync_from_terminal(mt5_service.account())
        capital = float(saved["capital"]) if saved else 1000.0
    set_key = request.args.get("set", "income")
    if set_key not in registry.SET_BY_KEY:
        return fail("Unknown bot set", 404)
    return jsonify(analytics.backtest_report(capital, set_key))


@app.get("/api/results")
def results():
    acc = mt5_service.account()
    saved = accounts.sync_from_terminal(acc)
    if not acc.get("connected"):
        return jsonify({"connected": False, "error": acc.get("error")})
    capital = float(saved["capital"])
    mg = magics()
    trades = mt5_service.closed_trades(mg)
    names = {s["key"]: f"{s['name']} ({s['set_name']})" for s in registry.STRATEGIES}
    df = pd.DataFrame(trades)
    per_bot = []
    for s in registry.STRATEGIES:
        bt = analytics.backtest_trades(s["key"])
        exp = float(bt["R"].mean() * analytics.risk_dollars(s["key"], capital)) if len(bt) else None
        sub = df[df["bot"] == s["key"]] if len(df) else df
        n = len(sub)
        per_bot.append({
            "key": s["key"], "set": s["set"], "name": names[s["key"]], "trades": n,
            "net": round(float(sub["pnl"].sum()), 2) if n else 0.0,
            "per_trade": round(float(sub["pnl"].mean()), 2) if n else None,
            "win_rate": round(float((sub["pnl"] > 0).mean() * 100), 1) if n else None,
            "expected_per_trade": round(exp, 2) if exp is not None else None,
            "expected_win_rate": round(float((bt["R"] > 0).mean() * 100), 1) if len(bt) else None,
        })
    if len(df):
        ct = pd.to_datetime(df["close_time"])
        m = analytics.metrics(ct, df["pnl"], capital)
        ser = analytics.series(ct, df["pnl"], capital)
    else:
        m, ser = {"trades": 0}, analytics.series([], [], capital)
    for t in trades:
        t["bot_name"] = names.get(t["bot"], t["bot"])
    return jsonify({"connected": True, "account": saved, "mt5": acc, "capital": capital,
                    "metrics": m, "series": ser, "per_bot": per_bot,
                    "trades": list(reversed(trades))[:500], "positions": mt5_service.positions(mg)})


# ---------------------------------------------------------------- long-term investing

def _invest_call(fn, *a):
    try:
        return jsonify(fn(*a))
    except invest.DataError as e:
        return fail(str(e))


@app.get("/api/invest/search")
def invest_search():
    return _invest_call(lambda q: {"results": invest.search(q)}, request.args.get("q", "")[:60])


@app.get("/api/invest/analyze/<symbol>")
def invest_analyze(symbol: str):
    return _invest_call(invest.analyze, symbol)


@app.post("/api/invest/refresh/<symbol>")
@local_only
def invest_refresh(symbol: str):
    return _invest_call(invest.refresh, symbol)


@app.get("/api/invest/top10")
def invest_top10():
    only = request.args.get("type")
    if only not in (None, "Stock", "ETF", "Crypto"):
        return fail("Unknown type")
    return _invest_call(invest.top10, 0 if request.args.get("n") == "all" else 10, only)


@app.get("/api/invest/favorites")
def invest_favorites():
    return _invest_call(invest.favorites)


@app.put("/api/invest/favorites")
@local_only
def invest_save_favorites():
    return _invest_call(lambda d: {"symbols": invest.save_favorites(d.get("symbols"))}, request.get_json(silent=True) or {})


@app.get("/api/invest/directory")
def invest_directory():
    return jsonify({"items": invest.directory()})


@app.get("/api/invest/logo/<symbol>")
def invest_logo(symbol: str):
    try:
        data = invest.logo(symbol)
    except invest.DataError:
        abort(404)
    if not data:
        abort(404)
    return Response(data, mimetype="image/png", headers={"Cache-Control": "public, max-age=604800"})


@app.get("/api/invest/portfolio")
def invest_portfolio():
    return jsonify(invest.load_portfolio())


@app.put("/api/invest/portfolio")
@local_only
def invest_save_portfolio():
    return _invest_call(invest.save_portfolio, request.get_json(silent=True) or {})


@app.post("/api/invest/plan")
@local_only
def invest_plan():
    return _invest_call(invest.plan, request.get_json(silent=True) or {})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    print(f"Dashboard: http://127.0.0.1:{args.port}")
    app.run(host="127.0.0.1", port=args.port, threaded=True, debug=False)


if __name__ == "__main__":
    main()
