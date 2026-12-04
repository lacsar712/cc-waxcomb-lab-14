# -*- coding: utf-8 -*-
"""失败测甲：正式转场仍写出休蜂草稿且上涨。"""
from __future__ import annotations

import pytest

from services import hive_svc
from wc_f14_fixture import (
    FORMAL_FLAG,
    HIVE_NO,
    harvest_row,
    ledger_count,
    rest_status_count,
    setup_case,
)


@pytest.mark.parametrize("target", ["休蜂", "休蜂草稿"])
def test_formal_relocation_rejects_rest_revert(target):
    case = setup_case()
    assert rest_status_count() == 0

    with pytest.raises(ValueError) as ei:
        hive_svc.update_status(case["hive_id"], target, "dispatcher")
    msg = str(ei.value)
    assert "正式转场" in msg
    assert "休蜂" in msg

    # 收口：休蜂草稿不涨、仍正式转场
    assert rest_status_count() == 0
    row = hive_svc.get_item(case["hive_id"])
    assert row["status"] == "正式"

    # 拒因留采蜜条
    h = harvest_row()
    assert h["status"] == "采蜜中"
    assert "正式转场" in (h.get("revert_reject") or "")

    # 正式转场键仍在切流账册
    assert ledger_count(HIVE_NO, FORMAL_FLAG) == 1


def test_hive_detail_reads_relocation_not_draft():
    case = setup_case()
    detail = hive_svc.detail(case["hive_id"])
    assert detail["status"] == "正式"
    assert detail["relocation"]["flag"] == FORMAL_FLAG
    assert detail.get("rest_draft") is None
