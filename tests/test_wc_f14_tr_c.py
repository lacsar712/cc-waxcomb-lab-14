# -*- coding: utf-8 -*-
"""争用失败测：同一转场档两端抢回改叠双写，账实偏了。"""
from __future__ import annotations

from services import hive_svc
from wc_f14_fixture import setup_case, rest_status_count
from race_wc_trialrev_14 import run_race


def test_concurrent_revert_does_not_double_write():
    case = setup_case()
    result = run_race(case["hive_id"], targets=("休蜂", "休蜂草稿"), actor="dispatcher")

    assert result["both_rejected"] is True
    assert result["rest_audit_rows"] <= 1, "同窗回改不得叠双"
    assert rest_status_count() == 0
    assert result["formal_ledger_rows"] == 1

    row = hive_svc.get_item(case["hive_id"])
    assert row["status"] == "正式"
