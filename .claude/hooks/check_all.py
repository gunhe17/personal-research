#!/usr/bin/env python3
"""편집 시 hook과 같은 코드 규칙 검사를 저장소 전체에 돌린다 — dev 서버·워커 시작과 수동 실행용.

규칙의 출처는 각 hook 스크립트(run_all)다. 여기는 모으기만 한다. 경고는 빼고 에러만 — 시작을 막는 건 확정 위반뿐.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
CHECKS = ["check_code_rules", "check_column_scope", "check_label_comments"]


# #
# run

def run() -> list[str]:
    return [
        f"[{name}] {error}"
        for name in CHECKS
        for error in _load(name).run_all()
    ]


# #
# internal

def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"_hook_{name}", HOOKS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    errors = run()
    if errors:
        sys.stderr.write("[코드 규칙] 위반 감지:\n" + "\n".join(f"  {error}" for error in errors) + "\n")
    sys.exit(2 if errors else 0)
