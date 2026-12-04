# -*- coding: utf-8 -*-
"""race_wc_trialrev_14：双会话同窗抢「回改休蜂」脚本。

两个会话对同一正式转场档同时尝试回改休蜂（各持不同草稿目标），
要求两端均被拒、休蜂审计账册不叠双、切流账册正式转场键仍为 1。
"""
from __future__ import annotations

import threading
from typing import Any, Iterable

from services import hive_svc
from wc_f14_fixture import (
    FORMAL_FLAG,
    HIVE_NO,
    ledger_count,
    rest_audit_rows,
)


def _attempt(hive_id: int, target: str, actor: str, barrier: threading.Barrier, out: list) -> None:
    try:
        barrier.wait(timeout=10)
    except threading.BrokenBarrierError:
        pass
    try:
        hive_svc.update_status(hive_id, target, actor)
        out.append({"target": target, "rejected": False, "error": None})
    except Exception as e:  # noqa: BLE001 - 记录两端结果
        out.append({"target": target, "rejected": True, "error": str(e)})


def run_race(
    hive_id: int,
    targets: Iterable[str] = ("休蜂", "休蜂草稿"),
    actor: str = "dispatcher",
) -> dict[str, Any]:
    targets = tuple(targets)
    barrier = threading.Barrier(len(targets))

    out: list[dict[str, Any]] = []
    threads = [
        threading.Thread(target=_attempt, args=(hive_id, t, actor, barrier, out), daemon=True)
        for t in targets
    ]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=30)

    both_rejected = len(out) == len(targets) and all(r["rejected"] for r in out)
    return {
        "attempts": out,
        "both_rejected": both_rejected,
        "rest_audit_rows": rest_audit_rows(HIVE_NO),
        "formal_ledger_rows": ledger_count(HIVE_NO, FORMAL_FLAG),
    }
