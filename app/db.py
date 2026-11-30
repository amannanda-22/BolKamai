"""Tiny SQLite layer. Zero external services: the DB is one file in a Docker volume."""
from __future__ import annotations

import os
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts INTEGER NOT NULL,
  kind TEXT NOT NULL,
  amount REAL NOT NULL DEFAULT 0,
  category TEXT, platform TEXT, minutes INTEGER, note TEXT, raw TEXT,
  demo INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS shifts(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  start_ts INTEGER NOT NULL, end_ts INTEGER,
  demo INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS reminders(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL, label TEXT, due_date TEXT NOT NULL,
  remind_time TEXT NOT NULL DEFAULT '09:00', lead_days INTEGER NOT NULL DEFAULT 7,
  demo INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_entries_ts ON entries(ts);
"""

_path: str | None = None


def db_path() -> str:
    """Resolve the DB file; fall back to the working dir if DB_PATH is not writable."""
    global _path
    if _path:
        return _path
    wanted = os.environ.get("DB_PATH", "/data/bolkamai.db")
    folder = os.path.dirname(wanted) or "."
    try:
        os.makedirs(folder, exist_ok=True)
        probe = os.path.join(folder, ".write-test")
        with open(probe, "a"):
            pass
        os.remove(probe)
        _path = wanted
    except OSError:
        _path = os.path.join(os.getcwd(), "bolkamai.db")
    return _path


@contextmanager
def conn() -> Iterator[sqlite3.Connection]:
    c = sqlite3.connect(db_path())
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init() -> None:
    with conn() as c:
        c.executescript(SCHEMA)


def add_entry(kind: str, amount: float = 0, category: str | None = None, platform: str | None = None,
              minutes: int | None = None, note: str | None = None, raw: str | None = None,
              ts: int | None = None, demo: int = 0) -> int:
    with conn() as c:
        cur = c.execute(
            "INSERT INTO entries(ts,kind,amount,category,platform,minutes,note,raw,demo) VALUES(?,?,?,?,?,?,?,?,?)",
            (ts or int(time.time()), kind, amount, category, platform, minutes, note, raw, demo),
        )
        return int(cur.lastrowid)


def delete_entry(entry_id: int) -> bool:
    with conn() as c:
        return c.execute("DELETE FROM entries WHERE id=?", (entry_id,)).rowcount > 0


def update_entry(entry_id: int, fields: dict[str, Any]) -> bool:
    allowed = {k: v for k, v in fields.items() if k in ("amount", "category", "platform", "minutes", "note")}
    if not allowed:
        return False
    sets = ", ".join(f"{k}=?" for k in allowed)
    with conn() as c:
        return c.execute(f"UPDATE entries SET {sets} WHERE id=?", (*allowed.values(), entry_id)).rowcount > 0


def add_reminder(kind: str, label: str | None, due_date: str, remind_time: str, lead_days: int,
                 demo: int = 0) -> int:
    with conn() as c:
        return int(c.execute(
            "INSERT INTO reminders(kind,label,due_date,remind_time,lead_days,demo) VALUES(?,?,?,?,?,?)",
            (kind, label, due_date, remind_time, lead_days, demo)).lastrowid)


def list_reminders() -> list[dict[str, Any]]:
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM reminders ORDER BY due_date").fetchall()]


def delete_reminder(rid: int) -> bool:
    with conn() as c:
        return c.execute("DELETE FROM reminders WHERE id=?", (rid,)).rowcount > 0


def entries_between(start: int, end: int) -> list[dict[str, Any]]:
    with conn() as c:
        rows = c.execute("SELECT * FROM entries WHERE ts>=? AND ts<? ORDER BY ts DESC", (start, end)).fetchall()
    return [dict(r) for r in rows]


def open_shift() -> dict[str, Any] | None:
    with conn() as c:
        r = c.execute("SELECT * FROM shifts WHERE end_ts IS NULL ORDER BY id DESC LIMIT 1").fetchone()
    return dict(r) if r else None


def start_shift(ts: int | None = None, demo: int = 0) -> int:
    with conn() as c:
        return int(c.execute("INSERT INTO shifts(start_ts,demo) VALUES(?,?)", (ts or int(time.time()), demo)).lastrowid)


def end_shift(shift_id: int, ts: int | None = None) -> None:
    with conn() as c:
        c.execute("UPDATE shifts SET end_ts=? WHERE id=?", (ts or int(time.time()), shift_id))


def add_closed_shift(start_ts: int, end_ts: int, demo: int = 0) -> None:
    with conn() as c:
        c.execute("INSERT INTO shifts(start_ts,end_ts,demo) VALUES(?,?,?)", (start_ts, end_ts, demo))


def shifts_between(start: int, end: int) -> list[dict[str, Any]]:
    with conn() as c:
        rows = c.execute(
            "SELECT * FROM shifts WHERE start_ts<? AND COALESCE(end_ts, ?)>?", (end, end, start)
        ).fetchall()
    return [dict(r) for r in rows]


def get_setting(key: str) -> str | None:
    with conn() as c:
        r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else None


def set_setting(key: str, value: str) -> None:
    with conn() as c:
        c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (key, value))


def count_entries() -> int:
    with conn() as c:
        return int(c.execute("SELECT COUNT(*) FROM entries").fetchone()[0])


def has_demo() -> bool:
    with conn() as c:
        return bool(c.execute("SELECT 1 FROM entries WHERE demo=1 LIMIT 1").fetchone()
                    or c.execute("SELECT 1 FROM shifts WHERE demo=1 LIMIT 1").fetchone()
                    or c.execute("SELECT 1 FROM reminders WHERE demo=1 LIMIT 1").fetchone())


def reset_all() -> None:
    with conn() as c:
        c.executescript("DELETE FROM entries; DELETE FROM shifts; DELETE FROM settings; DELETE FROM reminders;")


def clear_demo() -> None:
    with conn() as c:
        c.executescript("DELETE FROM entries WHERE demo=1; DELETE FROM shifts WHERE demo=1; DELETE FROM reminders WHERE demo=1;")
