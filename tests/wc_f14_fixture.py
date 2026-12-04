# -*- coding: utf-8 -*-
"""SH-南糯-04 回改休蜂夹具：正式转场已定，工艺员试图回改休蜂。

夹具先点红：本夹具按目标语义写入「正式转场键」，随后由三支红测验证
回改口必须拒绝、拒因落采蜜条、转场档不被萎蔫草稿覆盖。
"""
from __future__ import annotations

from pathlib import Path

import db as db_module

from db import connect, ensure_db, now_iso

ROOT = Path(__file__).resolve().parents[1]
GATE_DATA = ROOT / ".testdata_f14"

HIVE_NO = "HV-南糯-04"
SHIFT_NO = "SH-南糯-04"
YARD = "南糯场"
FORMAL_FLAG = "正式转场"
REST_REJECT_FLAG = "回改休蜂拒绝"
REST_DRAFT_FLAG = "休蜂草稿"
SHADOW_FLAG = "转场影子"

_LEDGER_DDL = """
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


def _ensure_revert_col(conn) -> None:
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(harvest_shift)").fetchall()}
    if "revert_reject" not in cols:
        conn.execute("ALTER TABLE harvest_shift ADD COLUMN revert_reject TEXT")


def setup_case() -> dict:
    """清掉本夹具指纹后，落到 SH-南糯-04 正式转场、蜂群正式的状态。"""
    db_module.DATA = GATE_DATA
    db_module.DB_PATH = GATE_DATA / "waxcomb.sqlite3"
    ensure_db()
    ts = now_iso()
    with connect() as conn:
        conn.executescript(_LEDGER_DDL)
        _ensure_revert_col(conn)
        conn.execute("DELETE FROM hive_registry WHERE hive_no=?", (HIVE_NO,))
        conn.execute("DELETE FROM harvest_shift WHERE shift_no=?", (SHIFT_NO,))
        conn.execute("DELETE FROM hive_switch_ledger WHERE hive_no=?", (HIVE_NO,))
        conn.execute("DELETE FROM rest_audit_ledger WHERE hive_no=?", (HIVE_NO,))

        cur = conn.execute(
            "INSERT INTO hive_registry(hive_no, yard, frames, status, note, actor, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (HIVE_NO, YARD, 24.0, "正式", "采蜜季正式转场", "fixture", ts, ts),
        )
        hive_id = int(cur.lastrowid)
        cur = conn.execute(
            "INSERT INTO harvest_shift(shift_no, hive_no, target_baum, status, note, actor, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (SHIFT_NO, HIVE_NO, 42.0, "采蜜中", "南糯采蜜季", "fixture", ts, ts),
        )
        shift_id = int(cur.lastrowid)
        conn.execute(
            "INSERT INTO hive_switch_ledger(hive_no, shift_no, flag, status, detail, actor, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (HIVE_NO, SHIFT_NO, FORMAL_FLAG, "正式", "转场键捺进切流账册", "fixture", ts, ts),
        )
        conn.commit()

    return {
        "hive_id": hive_id,
        "shift_id": shift_id,
        "hive_no": HIVE_NO,
        "shift_no": SHIFT_NO,
        "yard": YARD,
    }


def rest_status_count(hive_no: str = HIVE_NO) -> int:
    """蜂群册里落成休蜂/休蜂草稿的行数；拒回改后不得上涨。"""
    with connect() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) c FROM hive_registry WHERE hive_no=? AND status IN ('休蜂','休蜂草稿')",
                (hive_no,),
            ).fetchone()["c"]
        )


def ledger_count(hive_no: str, flag: str) -> int:
    with connect() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) c FROM hive_switch_ledger WHERE hive_no=? AND flag=?",
                (hive_no, flag),
            ).fetchone()["c"]
        )


def rest_ledger_count(hive_no: str, flag: str) -> int:
    with connect() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) c FROM rest_audit_ledger WHERE hive_no=? AND flag=?",
                (hive_no, flag),
            ).fetchone()["c"]
        )


def rest_audit_rows(hive_no: str = HIVE_NO) -> int:
    """休蜂审计账册影子行数（按 hive+shift 唯一，同窗不得叠双）。"""
    with connect() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) c FROM rest_audit_ledger WHERE hive_no=?", (hive_no,)
            ).fetchone()["c"]
        )


def harvest_row(shift_no: str = SHIFT_NO) -> dict:
    with connect() as conn:
        r = conn.execute(
            "SELECT * FROM harvest_shift WHERE shift_no=? ORDER BY id DESC LIMIT 1", (shift_no,)
        ).fetchone()
    return dict(r) if r else {}
