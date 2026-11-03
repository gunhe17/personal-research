from __future__ import annotations

import asyncio
import contextlib
import importlib
import io
import sys
import traceback
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parents[2]))
sys.path.insert(0, str(_HERE))

from personal_research.api.infrastructure.database.postgresql.session import transactional_test_session_helper


# #
# run

async def run_all(tests) -> int:
    passed, failed = 0, []
    for fn in tests:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                async with transactional_test_session_helper() as session:
                    await fn(session)
            print(f"  PASS  {fn.__module__}.{fn.__name__}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {fn.__module__}.{fn.__name__}  →  {type(e).__name__}: {e}")
            failed.append((fn.__name__, traceback.format_exc()))

    print(f"\n총 {passed + len(failed)}개 · 통과 {passed} · 실패 {len(failed)}")
    for name, tb in failed:
        print(f"\n--- {name} ---\n{tb}")
    return 1 if failed else 0


def collect(areas: list[str]) -> list:
    names = areas or sorted(
        path.stem for path in _HERE.glob("*.py")
        if path.stem not in ("run", "harness", "factories")
    )
    return [
        test
        for name in names
        for test in importlib.import_module(name).TESTS
    ]


if __name__ == "__main__":
    sys.exit(asyncio.run(run_all(collect(sys.argv[1:]))))
