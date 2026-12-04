# -*- coding: utf-8 -*-
from __future__ import annotations
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(os.environ.get("WAXCOMB_DATA") or "/data")
DB_PATH = DATA / "waxcomb.sqlite3"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL,
  role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS hive_registry(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  hive_no TEXT NOT NULL, yard TEXT NOT NULL, frames REAL NOT NULL,
  status TEXT NOT NULL, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS harvest_shift(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  shift_no TEXT NOT NULL, hive_no TEXT NOT NULL, target_baum REAL NOT NULL,
  status TEXT NOT NULL, revert_reject TEXT, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS comb_sample(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sample_no TEXT NOT NULL, shift_no TEXT NOT NULL, cells_pct REAL NOT NULL,
  status TEXT NOT NULL, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS extract_batch(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  extract_no TEXT NOT NULL, shift_no TEXT NOT NULL, kg REAL NOT NULL, gap_hours REAL NOT NULL,
  status TEXT NOT NULL, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS moisture_refract(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  refract_no TEXT NOT NULL, shift_no TEXT NOT NULL, brix REAL NOT NULL,
  status TEXT NOT NULL, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS adulteration_screen(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  screen_no TEXT NOT NULL, shift_no TEXT NOT NULL, flag TEXT NOT NULL,
  status TEXT NOT NULL, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS fill_batch(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fill_no TEXT NOT NULL, shift_no TEXT NOT NULL, liters REAL NOT NULL,
  status TEXT NOT NULL, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS label_seal(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  label_no TEXT NOT NULL, fill_no TEXT NOT NULL, batch_code TEXT NOT NULL,
  status TEXT NOT NULL, note TEXT, actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS audit_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  table_name TEXT, row_id INTEGER, action TEXT, detail TEXT, actor TEXT, created_at TEXT
);
"""

# 转场账册：正式转场键进切流账册（拒回刷）；回改休蜂被拒的影子进休蜂审计账册（双轨分流）。
LEDGER_SCHEMA = """
CREATE TABLE IF NOT EXISTS hive_switch_ledger(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  hive_no TEXT NOT NULL, shift_no TEXT NOT NULL,
  flag TEXT NOT NULL, status TEXT NOT NULL, detail TEXT,
  actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_switch_ledger
  ON hive_switch_ledger(hive_no, shift_no, flag);
CREATE TABLE IF NOT EXISTS rest_audit_ledger(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  hive_no TEXT NOT NULL, shift_no TEXT NOT NULL,
  flag TEXT NOT NULL, status TEXT NOT NULL, detail TEXT,
  actor TEXT, created_at TEXT, updated_at TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_rest_ledger
  ON rest_audit_ledger(hive_no, shift_no);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    DATA.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.executescript(LEDGER_SCHEMA)
        conn.commit()
        _migrate_columns(conn)
        conn.commit()


def _migrate_columns(conn: sqlite3.Connection) -> None:
    """旧库补列：harvest_shift.revert_reject（回改拒因留采蜜条）。"""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(harvest_shift)").fetchall()}
    if "revert_reject" not in cols:
        conn.execute("ALTER TABLE harvest_shift ADD COLUMN revert_reject TEXT")


def audit(table: str, row_id: int, action: str, detail: str, actor: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO audit_log(table_name, row_id, action, detail, actor, created_at) VALUES (?,?,?,?,?,?)",
            (table, row_id, action, detail, actor, now_iso()),
        )
        conn.commit()
