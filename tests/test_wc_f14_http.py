# -*- coding: utf-8 -*-
"""HTTP 端到端：按 SH-南糯-04 五页走查 + 回改休蜂被拒。"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import pytest

import db as db_module
from webtest import TestApp

from app_factory import create_app
from wc_f14_fixture import GATE_DATA, setup_case

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["hives.html", "harvests.html", "combs.html", "extracts.html", "labels.html"]


@pytest.fixture()
def app():
    old_data, old_path = db_module.DATA, db_module.DB_PATH
    db_module.DATA = GATE_DATA
    db_module.DB_PATH = GATE_DATA / "waxcomb.sqlite3"
    try:
        yield TestApp(create_app())
    finally:
        db_module.DATA, db_module.DB_PATH = old_data, old_path


def _login(app: TestApp) -> str:
    return app.post_json("/api/login", {"username": "dispatcher", "password": "waxcomb"}).json["token"]


def test_five_pages_load_and_revert_rejected(app):
    token = _login(app)
    h = {"X-Waxcomb-Token": token}

    for p in PAGES:
        r = app.get("/" + p, headers=h, status=200)
        assert "蜂巢脾蜜检" in r.text

    case = setup_case()
    # 采蜜班次页认正式转场
    snap = app.get(
        "/api/gate/snapshot?shift_no=" + quote(case["shift_no"], safe=""), headers=h
    ).json
    assert snap["hive"]["status"] == "正式"

    # 点回改休蜂 → 拒
    r = app.post_json(
        f"/api/hives/{case['hive_id']}/status", {"status": "休蜂"}, headers=h, status=400
    )
    assert "正式转场" in r.json["error"]

    # 采蜜列表读拒因
    rows = app.get("/api/harvests", headers=h).json["items"]
    row = [x for x in rows if x["shift_no"] == case["shift_no"]][0]
    assert "正式转场" in (row.get("revert_reject") or "")
    assert row["status"] == "采蜜中"

    # 蜂群详情对正式转场档
    detail = app.get(f"/api/hives/{case['hive_id']}/detail", headers=h).json
    assert detail["relocation"]["flag"] == "正式转场"
    assert detail["rest_draft"]["status"] == "已拒"

    # 读拆：转场班次 / 休蜂草稿 分栏
    split = app.get("/api/harvests/split", headers=h).json
    assert any(x["shift_no"] == case["shift_no"] for x in split["转场班次"])
    assert all(x["shift_no"] != case["shift_no"] for x in split["休蜂草稿"])
