"""임계값 설정. config.json 이 없으면 기본값을 사용한다."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULTS: dict = {
    "title": "Verification Report",
    "lizard": {"max_ccn": 10, "max_nloc": 80},
    # 커버리지 목표(%). null 이면 해당 지표는 판정에서 제외한다.
    "coverage": {"lines": 80, "functions": 80, "branches": 70, "mcdc": None},
    # 이 severity 의 Cppcheck 항목이 하나라도 있으면 FAIL
    "cppcheck": {"fail_on": ["error", "warning", "performance", "portability"]},
}


def load_config(path: Path | None) -> dict:
    cfg = json.loads(json.dumps(DEFAULTS))
    if path and path.exists():
        user = json.loads(path.read_text(encoding="utf-8"))
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg
