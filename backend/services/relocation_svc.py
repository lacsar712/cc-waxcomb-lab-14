# -*- coding: utf-8 -*-
"""SH-南糯-04 转场读引用闸：正式转场键受账册保护，回改休蜂须先过此闸。

设计（按工单）：
- 正式转场键捺进蜂群切流账册（hive_switch_ledger），拒回刷；
- 回改休蜂被拒的影子偷回进休蜂审计账册（rest_audit_ledger），双轨分流；
- 拒因留采蜜条（harvest_shift.revert_reject），供采蜜列表只读；
- 同窗回改：休蜂审计账册按 (hive_no, shift_no) 唯一，不得叠双。
"""
from __future__ import annotations

import sqlite3
import threading
from typing import Any

from db import audit, connect, now_iso

FORMAL_FLAG = "正式转场"
REST_DRAFT_FLAG = "休蜂草稿"
REST_STATUSES = ("休蜂", "休蜂草稿")

# 同窗回改：闸判定读的是只读归档的正式转场键（不改），落笔由 _WINDOW_LOCK 串行化，
# 账册唯一索引 (hive_no, shift_no) 再兜一层，确保两端同窗不叠双。
_WINDOW_LOCK = threading.RLock()


def _shift_for_hive(conn: sqlite3.Connection, hive_no: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM harvest_shift WHERE hive_no=? ORDER BY id DESC LIMIT 1", (hive_no,)
    ).fetchone()


def formal_relocation(conn: sqlite3.Connection, hive_no: str, shift_no: str) -> sqlite3.Row | None:
    """读正式转场键（只读归档层），不读萎蔫草稿。"""
    return conn.execute(
        "SELECT * FROM hive_switch_ledger WHERE hive_no=? AND shift_no=? AND flag=? "
        "ORDER BY id DESC LIMIT 1",
        (hive_no, shift_no, FORMAL_FLAG),
    ).fetchone()


def is_formal_relocated(hive_no: str | None, shift_no: str | None = None) -> bool:
    if not hive_no:
        return False
    with connect() as conn:
        if shift_no:
            return formal_relocation(conn, hive_no, shift_no) is not None
        return bool(
            conn.execute(
                "SELECT 1 FROM hive_switch_ledger WHERE hive_no=? AND flag=? LIMIT 1",
                (hive_no, FORMAL_FLAG),
            ).fetchone()
        )


def can_revert_rest(hive_no: str) -> tuple[bool, str]:
    """正式转场档禁回改休蜂草稿。返回 (可否, 拒因)。"""
    with connect() as conn:
        shift = _shift_for_hive(conn, hive_no)
        shift_no = shift["shift_no"] if shift else None
        if shift_no and formal_relocation(conn, hive_no, shift_no) is not None:
            return False, f"{hive_no} 已定正式转场（{shift_no}），禁回改休蜂草稿"
    return True, "未定正式转场，可回改休蜂"


def formal_revert_reason(hive_no: str) -> str:
    """回改拒绝原因（只读正式转场归档）。"""
    with connect() as conn:
        shift = _shift_for_hive(conn, hive_no)
        shift_no = shift["shift_no"] if shift else ""
    return f"{hive_no} 已定正式转场（{shift_no}），禁回改休蜂草稿"


def record_revert_reject(hive_no: str, target: str, actor: str, reason: str) -> None:
    """回改被拒：影子进休蜂审计账册（唯一不叠双），拒因留采蜜条。"""
    with _WINDOW_LOCK:
        ts = now_iso()
        with connect() as conn:
            shift = _shift_for_hive(conn, hive_no)
            shift_no = str(shift["shift_no"]) if shift else ""
            conn.execute(
                "INSERT OR IGNORE INTO rest_audit_ledger"
                "(hive_no, shift_no, flag, status, detail, actor, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (hive_no, shift_no, REST_DRAFT_FLAG, "已拒", f"回改 {target} 被拒：{reason}", actor, ts, ts),
            )
            if shift:
                conn.execute(
                    "UPDATE harvest_shift SET revert_reject=?, updated_at=? WHERE id=?",
                    (f"{target} 回改被拒：{reason}", ts, int(shift["id"])),
                )
            conn.commit()
    audit("hive_switch_ledger", 0, "rest_revert_reject", f"{hive_no} 回改 {target} 被拒：{reason}", actor)


def relocation_view(hive_no: str) -> dict[str, Any] | None:
    """蜂群册详情应读的正式转场档（而非萎蔫草稿）。"""
    with connect() as conn:
        shift = _shift_for_hive(conn, hive_no)
        if not shift:
            return None
        row = formal_relocation(conn, hive_no, str(shift["shift_no"]))
        if not row:
            return None
        return {
            "flag": row["flag"],
            "status": row["status"],
            "shift_no": row["shift_no"],
            "detail": row["detail"],
        }


def rest_draft_view(hive_no: str) -> dict[str, Any] | None:
    """旁的休蜂草稿层（只读，绝不覆盖正式转场）。"""
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM rest_audit_ledger WHERE hive_no=? ORDER BY id DESC LIMIT 1", (hive_no,)
        ).fetchone()
    if not row:
        return None
    return {"flag": row["flag"], "status": row["status"], "detail": row["detail"]}


def summary_counts() -> dict[str, int]:
    with connect() as conn:
        return {
            "formal_switch": conn.execute(
                "SELECT COUNT(*) c FROM hive_switch_ledger WHERE flag=?", (FORMAL_FLAG,)
            ).fetchone()["c"],
            "rest_audit": conn.execute("SELECT COUNT(*) c FROM rest_audit_ledger").fetchone()["c"],
        }
