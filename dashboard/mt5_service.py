"""Read-mostly access to the MetaTrader 5 terminal for the dashboard.

The only write action is switching the terminal's logged-in account (mt5.login without a
password, so MT5 uses the password saved in the terminal). The dashboard never places orders:
trading is done only by the bot processes it starts.
"""
from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone

try:
    import MetaTrader5 as mt5
except ImportError:  # dashboard still serves backtests without MT5
    mt5 = None

_lock = threading.RLock()
_ready = False

TRADE_MODES = {0: "DEMO", 1: "CONTEST", 2: "REAL"}


def _ensure() -> bool:
    global _ready
    if mt5 is None:
        return False
    if _ready and mt5.terminal_info() is not None:
        return True
    _ready = bool(mt5.initialize())
    return _ready


def account() -> dict:
    with _lock:
        if not _ensure():
            err = "MetaTrader5 package not installed" if mt5 is None else str(mt5.last_error())
            return {"connected": False, "error": err}
        a, ti = mt5.account_info(), mt5.terminal_info()
        if a is None:
            return {"connected": False, "error": f"No account logged in ({mt5.last_error()})"}
        return {
            "connected": True, "login": a.login, "server": a.server, "name": a.name,
            "company": a.company, "currency": a.currency, "leverage": a.leverage,
            "type": TRADE_MODES.get(a.trade_mode, "?"),
            "balance": round(a.balance, 2), "equity": round(a.equity, 2),
            "profit": round(a.profit, 2), "margin": round(a.margin, 2),
            "free_margin": round(a.margin_free, 2),
            "margin_level": round(a.margin_level, 1) if a.margin else None,
            "algo_allowed": bool(ti.trade_allowed) and bool(a.trade_expert),
            "terminal_connected": bool(ti.connected),
        }


def switch_account(login: int, server: str) -> tuple[bool, str]:
    with _lock:
        if not _ensure():
            return False, "MetaTrader 5 terminal not reachable"
        ok = mt5.login(int(login), server=server)
        if not ok:
            code, desc = mt5.last_error()
            return False, (f"MT5 could not log in to {login} on {server} ({code}: {desc}). Log in to this account "
                           "once in the MT5 terminal with 'Save password' ticked, then try again.")
        a = mt5.account_info()
        return True, f"Logged in to {a.login} ({TRADE_MODES.get(a.trade_mode, '?')})"


def _server_now() -> datetime:
    for sym in ("EURUSD", "US500Cash", "GOLD", "BTCUSD"):
        t = mt5.symbol_info_tick(sym)
        if t is not None and t.time:
            return datetime.fromtimestamp(t.time, tz=timezone.utc).replace(tzinfo=None)
    return datetime.now(timezone.utc).replace(tzinfo=None)


def positions(magics: dict[int, str]) -> list[dict]:
    """Open positions that belong to the dashboard's bots (matched by magic number)."""
    with _lock:
        if not _ensure():
            return []
        ps = mt5.positions_get() or ()
        out = []
        for p in ps:
            if p.magic not in magics:
                continue
            out.append({
                "ticket": p.ticket, "bot": magics[p.magic], "symbol": p.symbol,
                "side": "LONG" if p.type == 0 else "SHORT", "lots": p.volume,
                "open_price": p.price_open, "price": p.price_current, "sl": p.sl, "tp": p.tp,
                "profit": round(p.profit + p.swap, 2),
                "open_time": datetime.fromtimestamp(p.time, tz=timezone.utc).strftime("%Y-%m-%d %H:%M"),
            })
        return out


def today_realized(magics: dict[int, str]) -> float:
    """Net realized P&L today (server day) of the dashboard's bots."""
    with _lock:
        if not _ensure():
            return 0.0
        now = _server_now()
        day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        deals = mt5.history_deals_get(day - timedelta(days=30), now + timedelta(days=2)) or ()
        pos_magic = {d.position_id: d.magic for d in deals if d.entry == 0 and d.magic in magics}
        total = 0.0
        for d in deals:
            t = datetime.fromtimestamp(d.time, tz=timezone.utc).replace(tzinfo=None)
            if t < day:
                continue
            if d.magic in magics or d.position_id in pos_magic:
                total += d.profit + d.commission + d.swap + getattr(d, "fee", 0.0)
        return round(total, 2)


def closed_trades(magics: dict[int, str], since: datetime = datetime(2015, 1, 1)) -> list[dict]:
    """The broker's own record of the bots' closed positions on the logged-in account.

    Deals are grouped by position; a position counts as a bot's when its opening deal carries the
    bot's magic number (so a manual close of a bot position is still attributed to that bot).
    """
    with _lock:
        if not _ensure():
            return []
        deals = mt5.history_deals_get(since, datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=2)) or ()
    by_pos: dict[int, list] = {}
    for d in deals:
        if d.position_id:
            by_pos.setdefault(d.position_id, []).append(d)
    out = []
    for pid, ds in by_pos.items():
        ins = [d for d in ds if d.entry == 0]
        outs = [d for d in ds if d.entry in (1, 3)]
        if not ins or not outs or ins[0].magic not in magics:
            continue
        i0, o_last = ins[0], max(outs, key=lambda d: d.time)
        pnl = sum(d.profit + d.commission + d.swap + getattr(d, "fee", 0.0) for d in ds)
        vol_out = sum(d.volume for d in outs)
        out.append({
            "position": pid, "bot": magics[i0.magic], "symbol": i0.symbol,
            "side": "LONG" if i0.type == 0 else "SHORT", "lots": i0.volume,
            "open_time": datetime.fromtimestamp(i0.time, tz=timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "open_price": i0.price,
            "close_time": datetime.fromtimestamp(o_last.time, tz=timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "close_price": (sum(d.price * d.volume for d in outs) / vol_out) if vol_out else o_last.price,
            "pnl": round(pnl, 2), "closed_by": o_last.comment or "",
        })
    out.sort(key=lambda r: r["close_time"])
    return out


def server_time() -> str | None:
    with _lock:
        if not _ensure():
            return None
        return _server_now().strftime("%Y-%m-%d %H:%M:%S")
