from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from personal_research.api.config import is_develop


# #
# develop

# 운영 이미지엔 .claude/ 가 없을 수 있고 앱 코드가 .claude 를 import 하지 않도록 파일 경로로만 부른다
def check_code_rules() -> None:
    if not is_develop():
        return
    path = Path(__file__).resolve().parents[3] / ".claude" / "hooks" / "check_all.py"
    if not path.exists():
        return
    spec = importlib.util.spec_from_file_location("_check_all", path)
    if spec is None or spec.loader is None:
        return
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    errors = module.run()
    if errors:
        sys.stderr.write("[코드 규칙] 위반으로 시작 중단:\n" + "\n".join(f"  {error}" for error in errors) + "\n")
        raise SystemExit(2)
