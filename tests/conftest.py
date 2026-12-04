# -*- coding: utf-8 -*-
"""测试环境：把 backend 与 scripts 加入 import 路径（不改全局数据目录）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT / "backend", ROOT / "scripts", ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
