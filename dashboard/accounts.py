"""Saved trading accounts (login, server, label, the capital the bots trade).

No passwords are stored: switching uses the password saved in the MT5 terminal.
File: dashboard/accounts.json (kept out of git).
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

PATH = Path(__file__).resolve().parent / "accounts.json"
_lock = threading.Lock()


def _load() -> list[dict]:
    if not PATH.exists():
        return []
    try:
        return json.loads(PATH.read_text(encoding="utf-8")).get("accounts", [])
    except (OSError, ValueError):
        return []


def _save(rows: list[dict]) -> None:
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps({"accounts": rows}, indent=2), encoding="utf-8")
    tmp.replace(PATH)


def all_accounts() -> list[dict]:
    with _lock:
        return _load()


def get(login: int) -> dict | None:
    return next((a for a in all_accounts() if int(a["login"]) == int(login)), None)


def upsert(login: int, **fields) -> dict:
    with _lock:
        rows = _load()
        row = next((a for a in rows if int(a["login"]) == int(login)), None)
        if row is None:
            row = {"login": int(login)}
            rows.append(row)
        for k, v in fields.items():
            if v is not None:
                row[k] = v
        _save(rows)
        return row


def remove(login: int) -> None:
    with _lock:
        _save([a for a in _load() if int(a["login"]) != int(login)])


def sync_from_terminal(acc: dict) -> dict | None:
    """Register the account MT5 is logged into (first time) and refresh what we last saw of it."""
    if not acc.get("connected"):
        return None
    row = get(acc["login"])
    if row is None:
        label = f"{acc['company'].split()[0] if acc.get('company') else 'MT5'} {acc['type'].title()}"
        return upsert(acc["login"], server=acc["server"], label=label, type=acc["type"],
                      capital=float(round(acc["balance"])), currency=acc["currency"],
                      last_balance=acc["balance"])
    return upsert(acc["login"], server=acc["server"], type=acc["type"], currency=acc["currency"],
                  last_balance=acc["balance"])
