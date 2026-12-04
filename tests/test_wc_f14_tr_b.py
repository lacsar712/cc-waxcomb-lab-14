# -*- coding: utf-8 -*-
"""失败测乙：回改齐套灯把转场班次涂成可回休蜂绿。"""
from __future__ import annotations

import pytest

from services import hive_gate, hive_svc
from wc_f14_fixture import setup_case


def test_readiness_marks_rest_revert_blocked_not_green():
    case = setup_case()

    # 采蜜班次页认正式转场 → 点回改休蜂 → 被拒
    with pytest.raises(ValueError):
        hive_svc.update_status(case["hive_id"], "休蜂", "dispatcher")

    snap = hive_gate.snapshot(case["shift_no"])

    checks = {c["code"]: c for c in snap["readiness"]["checks"]}
    assert "revert_rest" in checks, "齐套灯缺回改休蜂检查"
    check = checks["revert_rest"]
    assert check["ok"] is False, "正式转场不得被涂成可回休蜂绿"
    assert "正式转场" in check["detail"]

    # 采蜜条读拒因
    assert "正式转场" in (snap["shift"].get("revert_reject") or "")
    assert snap["hive"]["status"] == "正式"
