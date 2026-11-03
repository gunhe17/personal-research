#!/usr/bin/env python3
"""api 코드 규칙 정적 검사. PostToolUse(Edit|Write)에서 바뀐 파일과 관련된 규칙만 돈다. 인자 없이 실행하면 전부 검사."""
from __future__ import annotations

import ast
import json
import re
import string
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
API = ROOT / "personal_research" / "api"
DOMAIN = API / "domain"
USECASE = API / "usecase"
ENDPOINT = API / "endpoint"
BEHAVIOR = API / "behavior"

# global.md [INV-1] 계층 — 작은 수가 위. 같은 계층끼리는 import 가능, domain ⊥ infrastructure
LAYERS = {"bin": 0, "server": 1, "worker": 1, "endpoint": 2, "behavior": 3, "usecase": 4, "domain": 5, "infrastructure": 5, "core": 6, "config": 6}

# 문서화된 완화 (repository.md) — domain repo 가 PostgresRepository 상속 + UniqueViolationError 를 AlreadyExistsError 로 변환
LAYER_RELAXED = {
    ("domain", "personal_research.api.infrastructure.database.postgresql.repository"),
    ("domain", "personal_research.api.infrastructure.database.common.exception"),
}

# 소스가 아닌 런타임 폴더 (수집물·CLI 홈·DB 파일)
RUNTIME = {"data", "database"}

# 추적 중인 위반 (아키텍처 작업 표) — 해소되면 지운다
LAYER_TRACKED = {
    "personal_research/api/infrastructure/database/postgresql/client.py": "I2",
}


# #
# dialect

def dialect_free() -> list[str]:
    return [
        f"{_rel(path)}: domain이 sqlalchemy.dialects 를 import — 방언 문법은 PostgresRepository 의 _ 메서드로 (repository.md)"
        for path in DOMAIN.rglob("*.py")
        if "sqlalchemy.dialects" in path.read_text()
    ]


# #
# aggregate folder

def aggregate_folder() -> list[str]:
    return [
        f"{_rel(path)}: 자식 엔티티 폴더에 repository — 자식은 루트 repo 로만 접근 (repository.md \"aggregate 폴더\")"
        for path in DOMAIN.glob("*/*/**/*_repository.py")
    ]


# #
# event reactions

def event_reactions() -> list[str]:
    registry = _assigned_literal(USECASE / "event_dispatch.py", "EVENT_REACTIONS")
    acts = _allowed_list(API / "core" / "value_object.py", "Act")
    entities = _source_entities()
    errors = []
    for event_name, reactions in registry.items():
        if not (USECASE / f"{event_name}.py").exists():
            errors.append(f"EVENT_REACTIONS[{event_name!r}]: 같은 이름의 usecase 없음 (EventGroup.name = usecase 파일명)")
        names = []
        for source, name in reactions:
            entity, _, act = source.partition(".")
            if entity not in entities or act not in acts:
                errors.append(f"EVENT_REACTIONS[{event_name!r}]: source {source!r} 가 EntityName×Act 조합 아님")
            names.append(name)
        if len(names) != len(set(names)):
            errors.append(f"EVENT_REACTIONS[{event_name!r}]: 기록 이름 중복 {names}")
    return errors


# #
# i18n catalog

def i18n_catalog() -> list[str]:
    catalog = _catalog(API / "core" / "i18n.py")
    errors = []
    for path in _sources("common/exception.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, ast.Call):
                continue
            keywords = {keyword.arg: keyword.value for keyword in node.keywords}
            if not isinstance(keywords.get("key"), ast.Constant):
                continue
            key = keywords["key"].value
            if key not in catalog:
                errors.append(f"{_rel(path)}:{node.lineno} 예외 key {key!r} 가 i18n _CATALOG 에 없음 — render KeyError→500 (i18n.py)")
                continue
            if set(catalog[key]) != {"KO", "EN"}:
                errors.append(f"{_rel(path)}:{node.lineno} i18n _CATALOG[{key!r}] 가 ko·en 둘 다 없음 ({sorted(catalog[key])})")
                continue
            params = keywords.get("params")
            if not isinstance(params, ast.Dict) or not all(isinstance(k, ast.Constant) for k in params.keys):
                errors.append(f"{_rel(path)}:{node.lineno} 예외 params 는 상수 key dict 리터럴로 — 템플릿 빈칸 대조 불가 (exception.md)")
                continue
            names = {k.value for k in params.keys}
            for locale, placeholders in sorted(catalog[key].items()):
                if names != placeholders:
                    errors.append(
                        f"{_rel(path)}:{node.lineno} 예외 key {key!r} params {sorted(names)} ≠ {locale} 템플릿 빈칸 {sorted(placeholders)} — render KeyError→500 (exception.md)"
                    )
    return errors


# #
# core alias

def endpoint_behaved() -> list[str]:
    identities = {"session", "event_group_id", "account_id", "team_id"}
    errors = []
    for path in sorted(ENDPOINT.glob("*.py")):
        for handler in ast.parse(path.read_text()).body:
            if not isinstance(handler, ast.AsyncFunctionDef) or not _behaved_envelope(handler):
                continue
            for arg in [*handler.args.posonlyargs, *handler.args.args, *handler.args.kwonlyargs]:
                if arg.arg in identities:
                    errors.append(f"{_rel(path)}:{arg.lineno} {handler.name} 가 {arg.arg} 를 직접 받음 — 봉투가 받는다, behaved.{arg.arg} 를 써라 (behavior.md)")
            for node in ast.walk(handler):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "run"):
                    continue
                for keyword in node.keywords:
                    if keyword.arg not in identities:
                        continue
                    value = keyword.value
                    if not (isinstance(value, ast.Attribute) and isinstance(value.value, ast.Name) and value.value.id == "behaved" and value.attr == keyword.arg):
                        errors.append(f"{_rel(path)}:{keyword.value.lineno} {handler.name} 의 {keyword.arg}= 는 behaved.{keyword.arg} 여야 함 — 인가된 값만 usecase로 (behavior.md)")
    return errors


def envelope_slots() -> list[str]:
    envelopes = _envelopes()
    errors = []
    for path in sorted(ENDPOINT.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in envelopes):
                continue
            slots = envelopes[node.func.id]
            given = [keyword for keyword in node.keywords if keyword.arg in slots]
            if [keyword.arg for keyword in given] != slots:
                errors.append(f"{_rel(path)}:{node.lineno} {node.func.id} 칸 순서 {[k.arg for k in given]} ≠ 봉투 시그니처 {slots} — 적은 순서 = 실행 순서 (behavior.md)")
            for keyword in given:
                value = keyword.value
                module = value.value.id if isinstance(value, ast.Attribute) and isinstance(value.value, ast.Name) and value.attr == "run" else None
                if module is None or not (module == keyword.arg or module.startswith(keyword.arg + "_")):
                    errors.append(f"{_rel(path)}:{keyword.value.lineno} {node.func.id} 칸 {keyword.arg}= 에는 {keyword.arg}.run 또는 {keyword.arg}_<변형>.run 만 (behavior.md)")
    return errors


def layering() -> list[str]:
    errors = []
    for path in sorted(_sources()):
        if "__pycache__" in path.parts:
            continue
        source = _layer_of(path.relative_to(API).parts[0].removesuffix(".py"))
        if source is None or _rel(path) in LAYER_TRACKED:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            modules = [node.module] if isinstance(node, ast.ImportFrom) and node.module else [alias.name for alias in node.names] if isinstance(node, ast.Import) else []
            for module in modules:
                parts = module.split(".")
                if parts[:2] != ["personal_research", "api"] or len(parts) < 3:
                    continue
                target = _layer_of(parts[2])
                if target is None or target == source:
                    continue
                if source == "domain" and path.name.endswith("_repository.py") and (source, module) in LAYER_RELAXED:
                    continue
                if LAYERS[target] < LAYERS[source] or LAYERS[target] == LAYERS[source] or source in ("core", "config") and target != "core":
                    errors.append(f"{_rel(path)}:{node.lineno} {source} → {target} import ({module}) — 위→아래만, domain ⊥ infrastructure (global.md [INV-1])")
    return errors


def usecase_shape() -> list[str]:
    errors = []
    for path in sorted(USECASE.glob("*.py")):
        public = [node for node in ast.parse(path.read_text()).body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_")]
        if [node.name for node in public] != ["run"]:
            errors.append(f"{_rel(path)}: 공개 함수는 run 하나 (실제: {[node.name for node in public]}) (usecase-flow.md)")
        for node in public:
            if node.name == "run" and not any(isinstance(d, ast.Name) and d.id == "typecheck" for d in node.decorator_list):
                errors.append(f"{_rel(path)}:{node.lineno} run 에 @typecheck 없음 (usecase-flow.md)")
    return errors


def usecase_output() -> list[str]:
    called = set()
    for path in ENDPOINT.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "run" and isinstance(node.func.value, ast.Name):
                called.add(node.func.value.id)
    errors = []
    for name in sorted(called):
        path = USECASE / f"{name}.py"
        if not path.exists():
            continue
        body = ast.parse(path.read_text()).body
        run = next((node for node in body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "run"), None)
        if not any(isinstance(node, ast.ClassDef) and node.name == "Output" for node in body) or run is None or run.returns is None or ast.unparse(run.returns) != "Output":
            errors.append(f"{_rel(path)}: endpoint 가 부르는 usecase 는 Output 클래스 + run(...) -> Output (usecase-flow.md [INV-8])")
    return errors


def repository_instance() -> list[str]:
    return [
        f"{_rel(path)}:{node.lineno} {node.func.id}(...) 인스턴스화 — repo 는 클래스 그대로 호출 (repository.md [INV-6])"
        for path in sorted(_sources())
        if "__pycache__" not in path.parts and "test" not in path.parts
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id.endswith("Repository")
    ]


def value_object_hint() -> list[str]:
    errors = []
    for path in sorted([*DOMAIN.rglob("*.py"), API / "core" / "value_object.py"]):
        if "__pycache__" in path.parts:
            continue
        for cls in ast.parse(path.read_text()).body:
            if not (isinstance(cls, ast.ClassDef) and any("ValueObject" in ast.unparse(base) for base in cls.bases)):
                continue
            for stmt in cls.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.target.id.startswith("_") and stmt.value is not None and not ast.unparse(stmt.annotation).startswith("ClassVar"):
                    errors.append(f"{_rel(path)}:{stmt.lineno} {cls.name}.{stmt.target.id} hint 는 ClassVar[...] 로 — 필드가 되어 생성자로 덮어쓰기 가능 (value-object.md)")
    return errors


def behavior_steps() -> list[str]:
    return [
        f"{_rel(path)}:{node.lineno} {envelope.name} 의 단계 {node.name} 는 _ 숨김 함수로 (behavior.md)"
        for path in sorted(BEHAVIOR.rglob("*.py"))
        if "__pycache__" not in path.parts
        for envelope in ast.parse(path.read_text()).body
        if isinstance(envelope, (ast.FunctionDef, ast.AsyncFunctionDef))
        for node in envelope.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name != "flow" and not node.name.startswith("_")
    ]


def endpoint_names() -> list[str]:
    errors = []
    for directory, prefixes, rule in [(ENDPOINT, ("get_", "post_", "put_", "patch_", "delete_"), "endpoint.md"), (ENDPOINT / "internal", ("on_",), "endpoint-internal.md")]:
        for path in sorted(directory.glob("*.py")):
            for node in ast.parse(path.read_text()).body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_") and not node.name.startswith(prefixes):
                    errors.append(f"{_rel(path)}:{node.lineno} 핸들러 {node.name} 는 {'/'.join(prefixes)} 접두 ({rule})")
    return errors


def core_alias() -> list[str]:
    errors = []
    for path in _sources():
        if "__pycache__" in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if not (isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("personal_research.api.core")):
                continue
            for alias in node.names:
                if alias.name[:1].isupper() and alias.asname != f"Core{alias.name}":
                    errors.append(
                        f"{_rel(path)}:{node.lineno} core 클래스 {alias.name} 를 별칭 없이 — `{alias.name} as Core{alias.name}` 로 (conventions.md \"core import\")"
                    )
    return errors


# #
# run

CHECKS = [
    (dialect_free, lambda path: path.is_relative_to(DOMAIN)),
    (aggregate_folder, lambda path: path.is_relative_to(DOMAIN)),
    (event_reactions, lambda path: path.is_relative_to(USECASE) or path.is_relative_to(DOMAIN / "event") or path == API / "core" / "value_object.py"),
    (i18n_catalog, lambda path: path.name == "exception.py" or path == API / "core" / "i18n.py"),
    (core_alias, lambda path: path.is_relative_to(API)),
    (endpoint_behaved, lambda path: path.is_relative_to(ENDPOINT)),
    (envelope_slots, lambda path: path.is_relative_to(ENDPOINT) or path.is_relative_to(BEHAVIOR)),
    (layering, lambda path: path.is_relative_to(API)),
    (usecase_shape, lambda path: path.is_relative_to(USECASE)),
    (usecase_output, lambda path: path.is_relative_to(USECASE) or path.is_relative_to(ENDPOINT)),
    (repository_instance, lambda path: path.is_relative_to(API)),
    (value_object_hint, lambda path: path.is_relative_to(DOMAIN) or path == API / "core" / "value_object.py"),
    (behavior_steps, lambda path: path.is_relative_to(BEHAVIOR)),
    (endpoint_names, lambda path: path.is_relative_to(ENDPOINT)),
]


def run() -> int:
    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        return 0

    file_path = (payload.get("tool_input") or {}).get("file_path", "")
    if payload and not file_path.endswith(".py"):
        return 0
    path = Path(file_path).resolve() if file_path else None

    errors = [
        error
        for check, relevant in CHECKS
        if path is None or relevant(path)
        for error in check()
    ]
    if not errors:
        return 0

    sys.stderr.write("[코드 규칙] 위반 감지:\n" + "\n".join(f"  {error}" for error in errors) + "\n")
    return 2


def run_all() -> list[str]:
    return [
        error
        for check, _ in CHECKS
        for error in check()
    ]


# #
# internal

def _rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def _sources(pattern: str = "*.py"):
    return (
        path for path in API.rglob(pattern)
        if path.relative_to(API).parts[0] not in RUNTIME
    )


def _assigned_literal(path: Path, name: str):
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return _literal(node.value)
    return {}


def _literal(node):
    if isinstance(node, ast.Dict):
        return {_literal(k): _literal(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, (ast.List, ast.Tuple)):
        items = [_literal(e) for e in node.elts]
        return tuple(i for i in items if i is not None) if isinstance(node, ast.Tuple) else items
    if isinstance(node, ast.Constant):
        return node.value
    return None


def _allowed_list(path: Path, name: str) -> tuple[str, ...]:
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ClassDef) and node.name == name:
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.target.id == "_allowed_list":
                    return tuple(_literal(stmt.value))
    return ()


def _source_entities() -> tuple[str, ...]:
    names = []
    for path in DOMAIN.glob("*/*_event.py"):
        for node in ast.parse(path.read_text()).body:
            if not isinstance(node, ast.ClassDef):
                continue
            for base in node.bases:
                if isinstance(base, ast.Subscript) and isinstance(base.value, ast.Name) and base.value.id == "CoreEvent" and isinstance(base.slice, ast.Name):
                    names.append(_snake(base.slice.id))
    return tuple(names)


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _catalog(path: Path) -> dict:
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_CATALOG" for t in node.targets) and isinstance(node.value, ast.Dict):
            return {
                k.value: {
                    loc.attr: _placeholders(template)
                    for loc, template in zip(v.keys, v.values)
                    if isinstance(loc, ast.Attribute)
                }
                for k, v in zip(node.value.keys, node.value.values)
                if isinstance(k, ast.Constant) and isinstance(v, ast.Dict)
            }
    return {}



def _placeholders(node) -> set[str]:
    if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
        return set()
    return {
        name for _, name, _, _ in string.Formatter().parse(node.value) if name
    }


def _behaved_envelope(handler: ast.AsyncFunctionDef) -> bool:
    for arg, default in zip(handler.args.kwonlyargs, handler.args.kw_defaults):
        if arg.arg == "behaved" and isinstance(default, ast.Call) and isinstance(default.func, ast.Name) and default.func.id.startswith("request"):
            return True
    return False


def _envelopes() -> dict[str, list[str]]:
    envelopes = {}
    for path in sorted(BEHAVIOR.rglob("*.py")):
        for node in ast.parse(path.read_text()).body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                slots = [arg.arg for arg in node.args.kwonlyargs if arg.annotation is not None and ast.unparse(arg.annotation).startswith("Callable")]
                if slots:
                    envelopes[node.name] = slots
    return envelopes


def _layer_of(name: str) -> str | None:
    return name if name in LAYERS else None



if __name__ == "__main__":
    sys.exit(run())

