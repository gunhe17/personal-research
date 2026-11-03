#!/usr/bin/env python3
"""column-scope.md 이름 대 info 일관성 검사. Base.metadata 를 introspect 한다."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DOMAIN = ROOT / "personal_research" / "api" / "domain"

sys.path.insert(0, str(ROOT))


AXES = {"team", "account", "org"}


def check() -> tuple[list[str], list[str]]:
    import personal_research.api.domain  # noqa: F401
    from personal_research.api.core.model import Base

    errors, warnings = [], []
    tables = Base.metadata.tables

    for name, table in sorted(tables.items()):
        scope_cols = [
            (c.name, c.info["scope"], c.primary_key)
            for c in table.columns
            if c.info.get("scope")
        ]

        # completeness
        if not scope_cols and table.info.get("scope") != "global":
            errors.append(f"{name}: 격리 안 됨. scope 컬럼 / root id-scope / 명시적 global 중 하나 필요")

        scoped = {n for n, _, _ in scope_cols}

        # scope 컬럼명은 축 referent 를 담아야. root id 는 예외
        for col, axis, is_pk in scope_cols:
            if not is_pk and not col.endswith(f"{axis}_id"):
                errors.append(f"{name}.{col}: scope={axis} 인데 이름이 *{axis}_id 아님")

        for column in table.columns:
            col = column.name
            if col == "id" or not col.endswith("_id"):
                continue
            referent = _referent(col, tables)

            # 축 이름인데 scope 없음 -> 격리냐 참조냐 확인
            if col[:-3].rsplit("_", 1)[-1] in AXES and col not in scoped:
                warnings.append(f"{name}.{col}: 축 이름인데 scope 없음. 격리냐 참조냐 확인")

            # FK referent 가 테이블도 ref/ref_by 도 없음 -> actor_id 류
            if referent is None and not (column.info.get("ref") or column.info.get("ref_by")):
                errors.append(f"{name}.{col}: FK referent 테이블 없음 + ref/ref_by 없음 ('{col[:-3]}' 의 어느 꼬리도 *s 테이블 아님)")

    return errors, warnings


def _referent(column: str, tables) -> str | None:
    # qualifier 를 벗기며 테이블과 일치하는 가장 긴 꼬리 — event_group_id → event_groups, actor_account_id → accounts
    segments = column[:-3].split("_")
    for start in range(len(segments)):
        candidate = "_".join(segments[start:])
        if candidate + "s" in tables:
            return candidate
    return None


def run_all() -> list[str]:
    errors, _ = check()
    return errors


def main() -> int:
    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        return 0
    file_path = (payload.get("tool_input") or {}).get("file_path", "")
    if payload and not (file_path.endswith(".py") and Path(file_path).resolve().is_relative_to(DOMAIN)):
        return 0

    errors, warnings = check()
    if not errors:
        return 0
    lines = [f"[column-scope 경고] {w}" for w in warnings] + [f"[column-scope 에러] {e}" for e in errors]
    sys.stderr.write("\n".join(lines) + "\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
